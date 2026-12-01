"""API client for the Norman hub.

The hub exposes a small unauthenticated JSON-over-HTTP API on the local network; the
endpoints and payload shapes are documented in docs/NORMAN_API.md.
"""

from __future__ import annotations

import asyncio
import codecs
from collections import deque
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import asdict, dataclass, field
import itertools
import json
import logging
import re
import time
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout
from homeassistant.exceptions import HomeAssistantError
from yarl import URL

from .const import (
    DEFAULT_CONTROL_INTERVAL,
    HUB_BUSY_RETRIES,
    HUB_BUSY_RETRY_DELAY,
    HUB_CMD_PAIRING_MODE,
    HUB_CMD_REPORT_BATTERY,
    HUB_CMD_REQUEST_STATUS,
    HUB_CMD_SCENE_GROUP,
    HUB_CMD_SET_TO_SCENE,
    HUB_CMD_SHUTTER_POSITION,
    HUB_CMD_STOP,
    HUB_COMMAND_SETTING,
    HUB_COMMAND_TRIGGER,
    HUB_ERROR_BUSY,
    HUB_PAIRING_START,
    HUB_PORT,
    NOTIF_MAX_BUFFER,
    NOTIF_MAX_DURATION,
    READ_CHUNK_SIZE,
    REQUEST_TIMEOUT,
    SENSITIVE_HUB_KEYS,
    TRAFFIC_BODY_LIMIT,
    TRAFFIC_LATEST_RAW_LIMIT,
    TRAFFIC_MAX_EXCHANGES,
)

_LOGGER = logging.getLogger(__name__)

# API endpoints
ENDPOINT_REGISTRATION = "/NM/v1/registration"
ENDPOINT_GET_ALL_PERIPHERAL = "/NM/v1/GetAllPeripheral"
ENDPOINT_STATUS = "/NM/v1/status"
ENDPOINT_CONTROL = "/NM/v1/control"
ENDPOINT_NOTIFICATION = "/NM/v1/notification"

# How much of a hub reply the debug log keeps. The traffic recorder keeps far more
# (TRAFFIC_BODY_LIMIT) for diagnostics; a log line only needs the start.
LOG_BODY_LIMIT = 500
REDACTED = "**REDACTED**"
# Far above any real reply (a thirteen-blind GetAllPeripheral is about 55 KB).
MAX_REPLY_BYTES = 1024 * 1024


def _redact_for_log(value: Any) -> Any:
    """Blank the hub's identifying fields (SENSITIVE_HUB_KEYS) at any depth.

    Diagnostics redact the same keys. A debug log gets pasted into public bug reports just
    as often, and it used to carry the hub's ThingName and location in the clear.
    """
    if isinstance(value, dict):
        return {
            key: REDACTED if key in SENSITIVE_HUB_KEYS else _redact_for_log(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_for_log(item) for item in value]
    return value


# The value of an identifying key in JSON text that does not parse -- a reply clipped short,
# or a piece of the notification stream: a string, an object one level deep (GeoLoc), or a
# bare number or literal, any of them possibly cut off at the end of the text.
_SENSITIVE_VALUE = re.compile(
    r'("(?:{keys})"\s*:\s*)(?:"(?:[^"\\]|\\.)*(?:"|$)|\{{[^{{}}]*(?:\}}|$)|[^,}}\]\s]+)'.format(
        keys="|".join(map(re.escape, sorted(SENSITIVE_HUB_KEYS)))
    )
)


def redact_hub_text(text: str) -> str:
    """Blank the hub's identifying fields (SENSITIVE_HUB_KEYS) in raw reply text.

    JSON is redacted by key and re-serialized compactly. Text that does not parse is matched
    key by key instead, so a reply clipped mid-way still loses the fields it reached.
    """
    try:
        data = json.loads(text)
        if isinstance(data, dict | list):
            return json.dumps(_redact_for_log(data), ensure_ascii=False, separators=(",", ":"))
    except (json.JSONDecodeError, RecursionError):
        return _SENSITIVE_VALUE.sub(rf'\1"{REDACTED}"', text)
    return text


def _body_for_log(text: str | None, secrets: tuple[str, ...]) -> str | None:
    """A hub reply for the debug log: identifying fields blanked, then truncated.

    Redacted by key (``redact_hub_text``), then by value for the ``secrets`` the client
    already knows.
    """
    if not text:
        return text
    text = redact_hub_text(text)
    for secret in secrets:
        text = text.replace(secret, REDACTED)
    return text[:LOG_BODY_LIMIT]


class NormanApiError(HomeAssistantError):
    """The hub answered, but with an error or an unparseable body.

    ``code`` is the hub's ``Error`` value when that is what failed, so callers can tell a
    transient refusal (``HUB_ERROR_BUSY``) from everything else; ``None`` otherwise.
    """

    def __init__(self, message: str, code: int | str | None = None) -> None:
        """Keep the hub's error code alongside the message."""
        super().__init__(message)
        self.code = code


class NormanConnectionError(HomeAssistantError):
    """The hub could not be reached, or the request timed out."""


@dataclass(slots=True)
class HubExchange:
    """One recorded exchange with the hub: a request/response pair or a stream event."""

    when: str  # ISO 8601, UTC
    kind: str  # "request" or "stream"
    endpoint: str
    duration_ms: float | None = None
    request: dict[str, Any] | None = None
    status: int | None = None
    response: str | None = None
    error: str | None = None

    def as_dict(self) -> dict[str, Any]:
        """Return the exchange as plain data for diagnostics."""
        return asdict(self)


@dataclass
class TrafficRecorder:
    """Keep the most recent raw exchanges with the hub, below the parsing layer.

    The coordinator's model drops every field it does not understand, so this is the only
    place an unknown blind type's payload or an unexpected status field can be seen. It is
    always on, and every part of it is bounded: the ring buffer holds ``max_exchanges``
    entries with bodies clipped to ``body_limit``, and the per-endpoint ``latest_raw`` keeps
    one body per endpoint clipped to the much larger ``latest_raw_limit``. Worst case is
    therefore about 3 MB of ring buffer plus 256 KB per endpoint; a realistic hub sits far
    below that. Everything here is exported by diagnostics.
    """

    max_exchanges: int = TRAFFIC_MAX_EXCHANGES
    body_limit: int = TRAFFIC_BODY_LIMIT
    # Applied to latest_raw only. Deliberately far above body_limit: these entries exist so
    # that an unknown field survives into a bug report, which a 16 KB clip would defeat.
    latest_raw_limit: int = TRAFFIC_LATEST_RAW_LIMIT
    exchanges: deque[HubExchange] = field(init=False)
    # Last complete raw response per endpoint, kept outside the ring buffer so a burst of
    # notifications cannot push the device list out of the export.
    latest_raw: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Size the ring buffer."""
        self.exchanges = deque(maxlen=self.max_exchanges)

    @staticmethod
    def _clip_to(body: str | None, limit: int) -> str | None:
        """Truncate ``body`` to ``limit`` characters, noting how much was dropped."""
        if body is None or len(body) <= limit:
            return body
        return f"{body[:limit]}… [{len(body) - limit} more bytes]"

    def _clip(self, body: str | None) -> str | None:
        """Clip a ring-buffer body, blanking its identifying fields first if it is cut.

        Diagnostics redact a body by key only when it parses as JSON, and a clipped one
        does not: a device list's location, hub name and time zone come before its rooms,
        well inside the part that is kept.
        """
        if body is not None and len(body) > self.body_limit:
            body = redact_hub_text(body)
        return self._clip_to(body, self.body_limit)

    def record(
        self,
        kind: str,
        endpoint: str,
        *,
        request: dict[str, Any] | None = None,
        status: int | None = None,
        response: str | None = None,
        error: str | None = None,
        started: float | None = None,
    ) -> None:
        """Append an exchange; ``started`` is a ``time.monotonic()`` reading."""
        if kind == "request" and response is not None and error is None:
            # Clipped far more generously than the ring buffer (see latest_raw_limit), so an
            # undocumented field still reaches the bug report it was kept for.
            latest = self._clip_to(response, self.latest_raw_limit)
            if latest is not None:
                self.latest_raw[endpoint] = latest
        self.exchanges.append(
            HubExchange(
                when=_utc_now_iso(),
                kind=kind,
                endpoint=endpoint,
                duration_ms=(
                    round((time.monotonic() - started) * 1000, 1) if started is not None else None
                ),
                request=request,
                status=status,
                response=self._clip(response),
                error=error,
            )
        )

    def as_dict(self) -> dict[str, Any]:
        """Return everything recorded, oldest exchange first."""
        return {
            "latest_raw": dict(self.latest_raw),
            "exchanges": [exchange.as_dict() for exchange in self.exchanges],
        }


def _utc_now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class JsonStreamParser:
    """Incrementally split a byte stream into the top-level JSON objects it contains.

    The notification endpoint is a long-poll that writes bare JSON objects back to back
    (no framing, no newlines). Bytes are decoded incrementally so a multi-byte UTF-8
    character split across two reads survives, and object boundaries are found with a
    scanner that tracks string state, so braces inside names and nested objects do not
    confuse the framing. Text outside any object is discarded.
    """

    def __init__(self, max_buffer: int = NOTIF_MAX_BUFFER) -> None:
        """Initialize the parser."""
        self._utf8 = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self._max_buffer = max_buffer
        self._buffer = ""
        # Scanner state, carried across feeds so each character is examined once
        self._pos = 0
        self._depth = 0
        self._in_string = False
        self._escaped = False
        self._last = ""  # last significant character outside a string

    def _reset(self) -> None:
        self._buffer = ""
        self._pos = 0
        self._depth = 0
        self._in_string = False
        self._escaped = False
        self._last = ""

    def feed(self, chunk: bytes) -> list[dict[str, Any]]:
        """Consume a chunk of bytes and return every object it completed."""
        self._buffer += self._utf8.decode(chunk)
        objects: list[dict[str, Any]] = []

        while self._pos < len(self._buffer):
            char = self._buffer[self._pos]
            self._pos += 1

            if self._depth == 0:
                if char == "{":
                    # Drop whatever preceded this object; it cannot be part of one
                    self._buffer = self._buffer[self._pos - 1 :]
                    self._pos = 1
                    self._depth = 1
                    self._last = "{"
                continue

            if self._in_string:
                if self._escaped:
                    self._escaped = False
                elif char == "\\":
                    self._escaped = True
                elif char == '"':
                    self._in_string = False
                    self._last = '"'
                continue
            if char.isspace():
                continue
            if char in '{"' and self._last not in ("{", ",", ":", "["):
                # JSON has no object or string here: the object before it was cut short.
                # Start again at the latest "{" -- this one, or one a cut string swallowed.
                start = self._buffer.rfind("{", 1, self._pos)
                if start < 0:
                    self._depth = 0
                    continue
                self._buffer = self._buffer[start:]
                self._pos = 1
                self._depth = 1
                self._last = "{"
                continue
            self._last = char
            if char == '"':
                self._in_string = True
            elif char == "{":
                self._depth += 1
            elif char == "}":
                self._depth -= 1
                if self._depth == 0:
                    segment = self._buffer[: self._pos]
                    self._buffer = self._buffer[self._pos :]
                    self._pos = 0
                    try:
                        obj = json.loads(segment)
                    except json.JSONDecodeError:
                        _LOGGER.debug("Skipping unparseable notification data: %s", segment)
                    else:
                        if isinstance(obj, dict):
                            objects.append(obj)

        if self._depth == 0:
            # Nothing pending; forget any trailing filler
            self._reset()
        elif len(self._buffer) > self._max_buffer:
            _LOGGER.debug(
                "Discarding %d bytes of unterminated notification data", len(self._buffer)
            )
            self._reset()

        return objects


class _ControlQueue:
    """Turns at the hub's radio for control sends: in order, except that a stop goes first.

    A stop is the one command whose worth falls with every second it waits; one that lags is
    worse than none. So it is served ahead of every other command still waiting, behind
    only the stops already there. That is safe because a stop takes its blinds over before
    it queues: a command it overtakes for one of them no longer holds it, and is dropped at
    its turn rather than sent after the stop (``still_wanted``). Commands for other blinds
    simply go after it. Used like a lock -- ``acquire``, then ``release`` -- so a test can
    hold the queue the way it would hold one.
    """

    def __init__(self) -> None:
        self._held = False
        # Whose turn is next, each waiter with whether it is a stop.
        self._waiters: deque[tuple[bool, asyncio.Future[None]]] = deque()

    def locked(self) -> bool:
        """Whether a send has the turn."""
        return self._held

    async def acquire(self, *, first: bool = False) -> None:
        """Wait for the turn; ``first`` (a stop) waits only behind other stops."""
        if not self._held and not self._waiters:
            self._held = True
            return
        waiter: asyncio.Future[None] = asyncio.get_running_loop().create_future()
        entry = (first, waiter)
        if first:
            ahead = sum(1 for is_first, _ in self._waiters if is_first)
            self._waiters.insert(ahead, entry)
        else:
            self._waiters.append(entry)
        try:
            await waiter
        except asyncio.CancelledError:
            if waiter.done() and not waiter.cancelled():
                # Handed the turn just as it was cancelled: pass it on.
                self.release()
            elif entry in self._waiters:
                # A release in the meantime may have passed over it already.
                self._waiters.remove(entry)
            raise

    def release(self) -> None:
        """Hand the turn to the next waiter, or free it."""
        while self._waiters:
            _, waiter = self._waiters.popleft()
            if not waiter.done():
                waiter.set_result(None)
                return
        self._held = False


class NormanApiClient:
    """API client for the Norman hub."""

    def __init__(self, host: str, session: ClientSession) -> None:
        """Initialize the API client.

        Args:
            host: IP address or hostname of the Norman hub.
            session: Shared aiohttp session (owned by Home Assistant, never closed here).

        """
        self.host = host
        self.base_url = URL.build(scheme="http", host=host, port=HUB_PORT)
        self._session = session
        self._thing_name: str | None = None
        self._task_ids = itertools.count(1)
        # The hub has a single radio and transmits to one blind at a time, so `control`
        # sends are serialised and spaced (``control_interval``, from the options), a stop
        # ahead of the rest. Only control is gated: status reads and the notification stream
        # are unaffected.
        self._control_lock = _ControlQueue()
        self._last_control: float | None = None
        # Seconds between control sends; set from the entry's options when it loads.
        self.control_interval = DEFAULT_CONTROL_INTERVAL
        self.traffic = TrafficRecorder()
        # Hub identity from the registration reply, for the hub device
        self.hub_model: str | None = None
        self.hub_firmware_version: str | None = None
        self.hub_wifi_ssid: str | None = None

    @property
    def thing_name(self) -> str | None:
        """Return the hub's ThingName, once registration has succeeded."""
        return self._thing_name

    def _next_task_id(self) -> int:
        """Return a request-scoped task id; the hub echoes it, so it only needs to vary."""
        return next(self._task_ids) % 10000

    async def _async_request(self, endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
        """POST a JSON payload and return the decoded JSON object.

        Every exchange, successful or not, is recorded in ``self.traffic`` and logged at
        debug level (identifying fields redacted, bodies truncated) for troubleshooting.

        Raises:
            NormanConnectionError: the hub could not be reached or timed out.
            NormanApiError: the hub replied with an HTTP error, a non-JSON body, or a body
                that is not a JSON object.

        """
        started = time.monotonic()
        status: int | None = None
        text: str | None = None
        oversized = False
        try:
            async with self._session.post(
                self.base_url.with_path(endpoint),
                json=payload,
                timeout=ClientTimeout(total=REQUEST_TIMEOUT),
            ) as response:
                status = response.status
                raw = bytearray()
                async for piece in response.content.iter_chunked(64 * 1024):
                    raw += piece
                    if len(raw) > MAX_REPLY_BYTES:
                        oversized = True
                        break
                # Not strict: one bad byte (a name the firmware cut mid-character) would
                # raise UnicodeDecodeError, past the error mapping callers rely on.
                text = bytes(raw[: TRAFFIC_BODY_LIMIT if oversized else None]).decode(
                    "utf-8", errors="replace"
                )
        except TimeoutError as err:
            # aiohttp's total timeout raises a bare TimeoutError, which is *not* a
            # ClientError, so it needs its own clause or it escapes as an unexpected error.
            error = f"Timed out talking to Norman hub at {self.host}"
            self._record(endpoint, payload, status, text, error, started)
            raise NormanConnectionError(error) from err
        except ClientError as err:
            error = f"Failed to connect to Norman hub at {self.host}: {err}"
            self._record(endpoint, payload, status, text, error, started)
            raise NormanConnectionError(error) from err

        if oversized:
            error = f"Reply from Norman hub for {endpoint} is over {MAX_REPLY_BYTES} bytes"
            self._record(endpoint, payload, status, text, error, started)
            raise NormanApiError(error)

        if status >= 400:
            error = f"Hub returned HTTP {status} for {endpoint}"
            self._record(endpoint, payload, status, text, error, started)
            raise NormanApiError(error)

        try:
            data = json.loads(text)
        except json.JSONDecodeError as err:
            error = f"Invalid JSON from Norman hub for {endpoint}"
            self._record(endpoint, payload, status, text, error, started)
            raise NormanApiError(error) from err
        if not isinstance(data, dict):
            error = f"Unexpected response shape from Norman hub for {endpoint}"
            self._record(endpoint, payload, status, text, error, started)
            raise NormanApiError(error)

        self._record(endpoint, payload, status, text, None, started)
        return data

    def _record(
        self,
        endpoint: str,
        payload: dict[str, Any],
        status: int | None,
        text: str | None,
        error: str | None,
        started: float,
    ) -> None:
        """Record an exchange and mirror it, redacted, to the debug log."""
        self.traffic.record(
            "request",
            endpoint,
            request=payload,
            status=status,
            response=text,
            error=error,
            started=started,
        )
        if not _LOGGER.isEnabledFor(logging.DEBUG):
            return
        secrets = (str(self._thing_name),) if self._thing_name else ()
        _LOGGER.debug(
            "POST %s %s -> %s %s%s",
            endpoint,
            _redact_for_log(payload),
            status,
            _body_for_log(text, secrets),
            f" ({error})" if error else "",
        )

    @staticmethod
    def _raise_on_error_code(data: dict[str, Any], what: str) -> None:
        """Raise NormanApiError when the hub's ``Error`` field signals a failure.

        The hub answers ``0`` on most endpoints but the string ``"Success."`` on the
        notification acknowledgement, so both spellings of success are accepted.
        """
        error = data.get("Error", 0)
        if error in (0, "0", None) or (isinstance(error, str) and error.lower().startswith("succ")):
            return
        code = int(error) if isinstance(error, str) and error.strip().isdigit() else error
        raise NormanApiError(f"{what} failed with error code: {error}", code=code)

    async def async_validate_connection(self) -> str | None:
        """Register with the hub and return its ThingName.

        Raises:
            NormanConnectionError: If the hub cannot be reached.
            NormanApiError: If the hub answers with an error.

        """
        data = await self._async_registration()
        return data.get("ThingName")

    async def _async_registration(self) -> dict[str, Any]:
        """Send registration request to get ThingName."""
        data = await self._async_request(ENDPOINT_REGISTRATION, {"Timestamp": int(time.time())})
        self._raise_on_error_code(data, "Registration")
        self._thing_name = data.get("ThingName")
        self.hub_model = data.get("Model") or self.hub_model
        self.hub_firmware_version = data.get("FirmwareVersion") or self.hub_firmware_version
        self.hub_wifi_ssid = data.get("WiFiSSID") or self.hub_wifi_ssid
        return data

    async def async_get_devices(self, *, validate: bool = True) -> dict[str, Any]:
        """Get the list of all devices (rooms, groups, peripherals) from the hub.

        ``validate`` False returns the reply as the hub sent it, a failed read included,
        for the ``get_hub_data`` action: a failed read is when a bug report needs it.
        """
        # GetAllPeripheral needs the ThingName obtained during registration
        if not self._thing_name:
            await self._async_registration()

        data = await self._async_request(
            ENDPOINT_GET_ALL_PERIPHERAL,
            {
                "ThingName": self._thing_name,
                "TaskID": self._next_task_id(),
                "Timestamp": int(time.time()),
            },
        )
        if not validate:
            return data
        status = data.get("status")
        if isinstance(status, dict) and status.get("code", 0) not in (0, "0", None):
            raise NormanApiError(f"GetAllPeripheral failed: {status.get('error', 'Unknown error')}")
        # Without a RoomList the reply names no rooms or blinds. Taking it as an empty house
        # would rename every device to its placeholder, so it counts as a failed read.
        results = data.get("results")
        if not isinstance(results, dict) or not isinstance(results.get("RoomList"), list):
            raise NormanApiError("GetAllPeripheral returned no RoomList")
        return data

    async def async_get_status(self, *, validate: bool = True) -> dict[str, Any]:
        """Get the current status (positions, battery, firmware) of all devices.

        ``validate`` False returns a reply carrying an error code too (``async_get_devices``).
        """
        data = await self._async_request(ENDPOINT_STATUS, {"Timestamp": int(time.time())})
        if validate:
            self._raise_on_error_code(data, "Status request")
        return data

    async def async_set_position(
        self,
        device_id: int,
        bottom_rail_position: int,
        middle_rail_position: int,
        *,
        still_wanted: Callable[[], bool] | None = None,
    ) -> bool:
        """Move a cover; False when it was dropped as no longer wanted (``_async_while_busy``).

        Args:
            device_id: PeripheralUID of the Norman device
            bottom_rail_position: Bottom rail position (0=closed, 100=open)
            middle_rail_position: Middle rail position (0=closed, 100=open)
            still_wanted: asked at the move's turn and before a busy hub is tried again

        Both rails always go together. The hub also accepts one on its own (the Norman
        app's group screen sends ``MiddleRailPosition`` alone), but sending both is what
        lets the integration carry a two-rail shade's other rail along in the same command.
        """
        return await self._async_move(
            device_id,
            {
                "BottomRailPosition": bottom_rail_position,
                "MiddleRailPosition": middle_rail_position,
            },
            still_wanted,
        )

    async def async_set_louvers(
        self, device_id: int, position: int, *, still_wanted: Callable[[], bool] | None = None
    ) -> bool:
        """Turn a Shutter's louvers to ``position``, 0-7 (7 closed, 3 horizontal).

        ``{"Position": n, "PeripheralUID": ...}`` is what the Norman app's network library
        builds for a Shutter (its CreateNormanPeripheral:position:). Not yet sent to a real
        Shutter from here. False when it was dropped as no longer wanted.
        """
        return await self._async_move(device_id, {HUB_CMD_SHUTTER_POSITION: position}, still_wanted)

    async def async_run_scene(
        self, room_id: int, scene_id: int, *, still_wanted: Callable[[], bool] | None = None
    ) -> bool:
        """Run a scene saved in a room: ``{"RoomID": R, "SetToScene": S}``.

        The hub moves each of the scene's blinds to the position it stored for it, in one
        request (docs/NORMAN_API.md, "Run a saved scene"). As with a room move, ``Error 0``
        means the hub accepted it, not that every blind moved; the coordinator watches each.
        False when it was dropped as no longer wanted.
        """
        return await self._async_while_busy(
            lambda: self.async_send_room_control(
                room_id, {HUB_CMD_SET_TO_SCENE: scene_id}, still_wanted=still_wanted
            ),
            f"scene {scene_id} in room {room_id}",
            still_wanted,
        )

    async def async_run_scene_group(
        self, group_id: str, *, still_wanted: Callable[[], bool] | None = None
    ) -> bool:
        """Run a group of room scenes: ``{"SceneGroupID": "<uuid>"}``, with no RoomID.

        The group's id is the whole scope, so the room field is left out; the hub fans the
        command out to every member scene's room itself. False when it was dropped as no
        longer wanted.
        """
        return await self._async_while_busy(
            lambda: self.async_send_room_control(
                None, {HUB_CMD_SCENE_GROUP: group_id}, still_wanted=still_wanted
            ),
            f"scene group {group_id}",
            still_wanted,
        )

    async def async_set_room_position(
        self,
        room_id: int | None,
        bottom_rail_position: int,
        middle_rail_position: int,
        *,
        still_wanted: Callable[[], bool] | None = None,
    ) -> bool:
        """Move every blind in a room, or on the hub (``room_id`` None), in one request.

        Every blind in scope is sent the same pair. Both rails always go: the hub refused a
        room request carrying only ``MiddleRailPosition`` (Error 2), and one carrying only
        ``BottomRailPosition`` set every blind's middle-rail target to 0 (docs/NORMAN_API.md,
        "Room-wide and hub-wide control"). An ``Error 0`` reply means the hub accepted it,
        not that every blind moved; the coordinator watches each blind afterwards. False
        when it was dropped as no longer wanted.
        """
        fields = {
            "BottomRailPosition": bottom_rail_position,
            "MiddleRailPosition": middle_rail_position,
        }
        return await self._async_while_busy(
            lambda: self.async_send_room_control(room_id, fields, still_wanted=still_wanted),
            "every blind" if room_id is None else f"room {room_id}",
            still_wanted,
        )

    async def async_send_blind_preset(
        self,
        room_id: int,
        group_id: int,
        fields: dict[str, Any],
        device_id: int | None = None,
        *,
        still_wanted: Callable[[], bool] | None = None,
    ) -> bool:
        """Send one blind a preset (``Switch`` or ``Favorite``) by its room and group.

        A preset moves the blind, so a busy hub is waited out as it is for a move
        (``_async_while_busy``). False when it was dropped as no longer wanted.
        """
        return await self._async_while_busy(
            lambda: self.async_send_blind_control(
                room_id, group_id, fields, device_id, still_wanted=still_wanted
            ),
            f"group {group_id} in room {room_id}",
            still_wanted,
        )

    async def async_send_room_preset(
        self,
        room_id: int | None,
        fields: dict[str, Any],
        *,
        still_wanted: Callable[[], bool] | None = None,
    ) -> bool:
        """Send a preset to every blind in a room, or on the hub (``room_id`` None).

        Waited out while the hub answers busy, as a room move is. False when it was dropped
        as no longer wanted.
        """
        return await self._async_while_busy(
            lambda: self.async_send_room_control(room_id, fields, still_wanted=still_wanted),
            "every blind" if room_id is None else f"room {room_id}",
            still_wanted,
        )

    async def _async_move(
        self,
        device_id: int,
        fields: dict[str, Any],
        still_wanted: Callable[[], bool] | None = None,
    ) -> bool:
        """Send one blind a move, retrying while the hub answers busy."""
        return await self._async_while_busy(
            lambda: self.async_send_control(device_id, fields, still_wanted=still_wanted),
            str(device_id),
            still_wanted,
        )

    async def _async_while_busy(
        self,
        send: Callable[[], Awaitable[dict[str, Any] | None]],
        target: str,
        still_wanted: Callable[[], bool] | None = None,
    ) -> bool:
        """Send a move, retrying while the hub answers busy; False if it was dropped.

        A move -- a position, louvers, a preset or a scene -- that the hub answers with
        ``Error 2`` is retried, ``HUB_BUSY_RETRIES`` times and ``HUB_BUSY_RETRY_DELAY``
        seconds apart, before the error is raised. Every move sent while the hub was sweeping
        its blinds after a refresh answered 2, and the same moves succeeded once the sweep was
        over (const.py, ``HUB_ERROR_BUSY``), so a wait is the fix. Any other error is raised
        at once. A stop and a jog are not sent through here: a stop seconds late halts the
        blind somewhere other than where it was meant to, and a jog nudges it after nobody is
        asking any more.

        The hub never carried out the refused move, so one that ``still_wanted`` says has
        been overtaken during the wait -- a stop, or a newer command for the same blinds --
        is dropped rather than sent after it, as one overtaken while it waited its turn is
        (``_async_control``).
        """
        for attempt in range(HUB_BUSY_RETRIES + 1):
            try:
                if await send() is None:
                    return False
            except NormanApiError as err:
                if err.code != HUB_ERROR_BUSY or attempt == HUB_BUSY_RETRIES:
                    raise
                _LOGGER.debug(
                    "Hub answered busy (Error %s) moving %s; retrying in %s s (%s of %s)",
                    HUB_ERROR_BUSY,
                    target,
                    HUB_BUSY_RETRY_DELAY,
                    attempt + 1,
                    HUB_BUSY_RETRIES,
                )
                await asyncio.sleep(HUB_BUSY_RETRY_DELAY)
                if still_wanted is not None and not still_wanted():
                    _LOGGER.debug("Dropped the retry for %s: another command took over", target)
                    return False
            else:
                return True
        return False  # pragma: no cover - the last attempt returns or raises

    async def async_request_status(self, device_id: int) -> None:
        """Ask one blind to report in.

        ``{"StatusRequest": 0, "PeripheralUID": ...}`` is what the Norman app's network
        library builds for a per-blind status request. The hub relays it over the radio and
        the blind answers within a few seconds: its ``Timestamp`` in ``status`` moves and the
        hub pushes a notification naming it. Nothing moves. This is the per-blind form of
        the app's "refresh" on its device & battery status screen.
        """
        await self.async_send_control(device_id, {HUB_CMD_REQUEST_STATUS: HUB_COMMAND_SETTING})

    async def async_request_battery_report(
        self, room_id: int | None = None, *, still_wanted: Callable[[], bool] | None = None
    ) -> None:
        """Send the Norman app's battery report to a room or the hub; it can close shades.

        ``{"ReportBatteryLevel": 0}`` has closed type 48 roller shades and type 33 cellular
        shades in live tests, so status refresh never sends it: only the explicitly named
        Report battery levels buttons do. ``room_id`` of ``None`` addresses the whole hub,
        and a ``PeripheralUID`` does not confine it to one blind. The app sent it from its
        device & battery status screen (captured 2026-09-18). The hub then polls its blinds
        one after another, and despite the name each reply carries position and last-seen
        as well as battery. ``still_wanted`` drops it at its turn once another command has
        taken one of its blinds over (``_async_control``).
        """
        await self.async_send_room_control(
            room_id, {HUB_CMD_REPORT_BATTERY: HUB_COMMAND_SETTING}, still_wanted=still_wanted
        )

    async def async_start_pairing(self) -> None:
        """Open the hub's pairing window.

        ``{"PairingMode": 5}`` with no scope field, as the app sends when adding a blind.
        The hub then reports ``PairingMode: 5`` in ``status`` for ten minutes. It refuses
        (Error 8, or 10 in an earlier capture) while busy, for instance during a sweep.
        """
        await self.async_send_room_control(None, {HUB_CMD_PAIRING_MODE: HUB_PAIRING_START})

    async def async_stop(self, device_id: int) -> None:
        """Stop a cover's motor where it is.

        Sends ``MotorStop: 170`` exactly as the Norman app does; the hub echoes the field
        back and the blind's target positions catch up on the next status read.
        """
        await self.async_send_control(device_id, {HUB_CMD_STOP: HUB_COMMAND_TRIGGER})

    async def _async_control(
        self, payload: dict[str, Any], still_wanted: Callable[[], bool] | None = None
    ) -> dict[str, Any] | None:
        """POST to the control endpoint, serialised and paced; None if it was dropped.

        Every control send goes through here. The hub acks a command it cannot deliver
        (``Error 0``, target stored, blind never moves), so a burst of commands is lost
        silently; ``DEFAULT_CONTROL_INTERVAL`` in const.py has the measurement. The queue
        makes concurrent callers take turns rather than collide, a stop first
        (``_ControlQueue``), and the gap is measured from the end of the previous send, so a
        slow hub reply counts towards it.

        A command that ``still_wanted`` says has been overtaken while it waited -- a stop or
        a newer command took its blinds over -- is not sent: it would only start the blinds
        moving for the newer command to undo. It takes no time at the radio, either.
        """
        await self._control_lock.acquire(first=HUB_CMD_STOP in payload)
        try:
            if self._overtaken(payload, still_wanted):
                return None
            if self._last_control is not None:
                gap = time.monotonic() - self._last_control
                if gap < self.control_interval:
                    await asyncio.sleep(self.control_interval - gap)
                    if self._overtaken(payload, still_wanted):
                        return None
            try:
                return await self._async_request(ENDPOINT_CONTROL, payload)
            finally:
                self._last_control = time.monotonic()
        finally:
            self._control_lock.release()

    @staticmethod
    def _overtaken(payload: dict[str, Any], still_wanted: Callable[[], bool] | None) -> bool:
        """Whether a command is no longer wanted at its turn (logged when it is not)."""
        if still_wanted is None or still_wanted():
            return False
        _LOGGER.debug("Dropped %s at its turn: another command took over", _redact_for_log(payload))
        return True

    async def async_send_control(
        self,
        device_id: int,
        fields: dict[str, Any],
        *,
        still_wanted: Callable[[], bool] | None = None,
    ) -> dict[str, Any] | None:
        """POST arbitrary fields to the control endpoint for one peripheral.

        ``PeripheralUID``, ``Timestamp`` and ``TaskID`` are filled in; ``fields`` is merged
        on top. This is what ``async_set_position`` and ``async_stop`` use, and what the
        ``send_hub_command`` action exposes for the other verbs the hub advertises (see
        docs/NORMAN_API.md, "Control verbs"). Returns the hub's reply, or None when
        ``still_wanted`` dropped the command at its turn (``_async_control``).
        """
        data = await self._async_control(
            {
                "PeripheralUID": device_id,
                "Timestamp": int(time.time()),
                "TaskID": self._next_task_id(),
                **fields,
            },
            still_wanted,
        )
        if data is not None:
            self._raise_on_error_code(data, "Control request")
        return data

    async def async_send_blind_control(
        self,
        room_id: int,
        group_id: int,
        fields: dict[str, Any],
        device_id: int | None = None,
        *,
        still_wanted: Callable[[], bool] | None = None,
    ) -> dict[str, Any] | None:
        """POST a verb addressed at one blind by its room and group.

        The ``Switch`` and ``Favorite`` verbs are **not** addressed by ``PeripheralUID``: the
        app targets a single blind with ``RoomID`` + ``GroupID``, which is unique per blind
        (``GroupID`` is the blind's remote-control button within its room). A
        ``PeripheralUID`` is sent alongside when known, as the app does, but the pair is what
        selects the blind -- captured from the app's per-blind Best Privacy / Best View /
        Favorite buttons. None when ``still_wanted`` dropped it at its turn.
        """
        payload: dict[str, Any] = {
            "RoomID": room_id,
            "GroupID": group_id,
            "Timestamp": int(time.time()),
            "TaskID": self._next_task_id(),
            **fields,
        }
        if device_id is not None:
            payload["PeripheralUID"] = device_id
        data = await self._async_control(payload, still_wanted)
        if data is not None:
            self._raise_on_error_code(data, "Blind control request")
        return data

    async def async_send_room_control(
        self,
        room_id: int | None,
        fields: dict[str, Any],
        *,
        still_wanted: Callable[[], bool] | None = None,
    ) -> dict[str, Any] | None:
        """POST a room- or hub-wide command in a single request.

        The hub accepts ``RoomID`` in place of ``PeripheralUID`` for ``Switch``,
        ``Favorite``, both position fields together, ``MotorStop``, and the fine-tune
        verbs (docs/NORMAN_API.md, "Room-wide and hub-wide control"). The Norman app
        sends the presets and battery-report commands; the other room and hub forms were
        confirmed by direct tests. An unscoped ``StatusRequest`` also reached all blinds
        in one live test, while ``RoomID`` did not constrain that verb.

        ``room_id`` of ``None`` omits the field entirely, which addresses **every blind on
        the hub** -- an empty scope means "everything", not "nothing", so never pass None
        expecting a no-op. Returns the hub's reply, or None when ``still_wanted`` dropped
        the command at its turn.
        """
        payload: dict[str, Any] = {
            "Timestamp": int(time.time()),
            "TaskID": self._next_task_id(),
            **fields,
        }
        if room_id is not None:
            payload["RoomID"] = room_id
        data = await self._async_control(payload, still_wanted)
        if data is not None:
            self._raise_on_error_code(data, "Room control request")
        return data

    async def async_listen_notifications(
        self, on_connect: Callable[[], None] | None = None
    ) -> AsyncIterator[dict[str, Any]]:
        """Yield peripheral state-change notifications from the hub's long-poll.

        Returns normally when NOTIF_MAX_DURATION elapses (the caller should simply
        reconnect) and raises NormanConnectionError if the hub closes the stream or the
        connection fails. ``on_connect`` is called once the hub has answered and the stream
        is open, before anything has arrived on it.
        """
        loop = asyncio.get_running_loop()
        deadline = loop.time() + NOTIF_MAX_DURATION
        parser = JsonStreamParser()

        try:
            # The hub answers at once, with an acknowledgement, and then stays quiet for as
            # long as nothing changes. Only that first answer is waited for with a limit: a
            # hub that took the connection and never answered would otherwise hold the
            # stream open forever, with no update arriving and no reconnect.
            async with (
                asyncio.timeout(REQUEST_TIMEOUT) as answer,
                self._session.post(
                    self.base_url.with_path(ENDPOINT_NOTIFICATION),
                    timeout=ClientTimeout(total=None),
                ) as response,
            ):
                answer.reschedule(None)
                if response.status >= 400:
                    self.traffic.record(
                        "stream",
                        ENDPOINT_NOTIFICATION,
                        status=response.status,
                        error="refused",
                    )
                    raise NormanConnectionError(
                        f"Notification stream refused with HTTP {response.status}"
                    )
                self.traffic.record("stream", ENDPOINT_NOTIFICATION, status=response.status)
                if on_connect is not None:
                    on_connect()
                content = response.content
                while True:
                    remaining = deadline - loop.time()
                    if remaining <= 0:
                        break
                    try:
                        chunk = await asyncio.wait_for(
                            content.read(READ_CHUNK_SIZE), timeout=remaining
                        )
                    except TimeoutError:
                        break
                    if not chunk:
                        self.traffic.record("stream", ENDPOINT_NOTIFICATION, error="closed by hub")
                        raise NormanConnectionError("Notification stream closed by hub")
                    self.traffic.record(
                        "stream",
                        ENDPOINT_NOTIFICATION,
                        response=chunk.decode(errors="replace"),
                    )
                    for obj in parser.feed(chunk):
                        # The hub first acknowledges the subscription with a bare Error
                        # object. State changes carry PeripheralList (ids of the blinds
                        # that moved); edits made in the Norman app carry UpdateTime
                        # (which of room / peripheral / device / schedule changed).
                        if "PeripheralList" in obj or "UpdateTime" in obj:
                            yield obj
        except ClientError as err:
            self.traffic.record("stream", ENDPOINT_NOTIFICATION, error=str(err))
            raise NormanConnectionError(f"Notification listener connection error: {err}") from err
        except TimeoutError as err:
            self.traffic.record("stream", ENDPOINT_NOTIFICATION, error="no answer")
            raise NormanConnectionError(
                f"Notification stream not answered within {REQUEST_TIMEOUT} seconds"
            ) from err

        _LOGGER.debug(
            "Max notification connection time reached (%s seconds); reconnecting",
            NOTIF_MAX_DURATION,
        )
