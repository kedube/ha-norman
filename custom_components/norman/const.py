"""Constants for the Norman integration."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.const import Platform

DOMAIN = "norman"
MANUFACTURER = "Norman"


def default_title(host: str) -> str:
    """The title a new entry gets: registration does not carry the name set in the app."""
    return f"Norman Hub ({host})"


def is_default_title(title: str) -> bool:
    """Whether ``title`` is one the integration gave, for this or an earlier address."""
    return title.startswith("Norman Hub (") and title.endswith(")")


# Platforms
PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.COVER,
    Platform.NUMBER,
    Platform.SCENE,
    Platform.SELECT,
    Platform.SENSOR,
]

# The hub speaks plain HTTP on a fixed port on the local network; there is no TLS and no
# authentication in the vendor protocol (see docs/NORMAN_API.md).
HUB_PORT = 10123

# Per-request timeout for the short command/status endpoints, in seconds.
REQUEST_TIMEOUT = 10

# There is no poll and no timed wake sweep. Every change to the hub's cache seen so far came
# with a notification -- a blind reporting in, a command sent through the hub -- and each one
# triggers a `status` read; the listener also re-reads `status` every time it cycles the stream
# (NOTIF_MAX_DURATION, 300 s) or reconnects, so a missed notification is out of date for five
# minutes at most. Earlier releases offered both as options, off by default: a poll that
# only narrowed that window, re-reading the hub's cache, and a sweep that asked each blind
# unheard-from for a day to report in. Home Assistant's own update_entity action re-reads on
# any schedule, and Request status or Refresh blinds has blinds report in.

# The move watchdog. The hub answers Error 0 for a command it never transmits, and nothing
# it says straight away tells the two apart: the reply echoes the command, and the
# notification that follows is stamped the same millisecond, so it is the hub announcing its
# own stored target (diagnostics, 2026-09-21). A blind that ignores a move leaves the hub
# reporting the old position with the new target -- indefinitely, until the blind next
# reports in (one blind sat at middle 0 / target 100 for twelve minutes on 2026-09-18). The
# only proof of delivery is the blind reporting a new position, which it does when it stops
# moving, 10-45 s later -- or, for the Den's single-rail shades on 2026-10-15, only 55-90 s
# later, though they had stopped within 30 s and answered a status request in 4 s. So each command is followed by a background watch that ends as soon
# as the blind reports progress; if it stays silent for MOVE_TIMEOUT it is asked to report in,
# and if it then shows it never moved the command is sent again, up to MOVE_ATTEMPTS sends in
# all. A large shade takes ~30 s to travel end to end, so the timeout leaves a margin.
MOVE_TIMEOUT = 60.0
MOVE_REPORT_WAIT = 10.0
MOVE_ATTEMPTS = 3
# How long a blind counts as on its way once the hub has a target for it that it has not
# reached: the whole time the move watchdog keeps checking and resending a move. Past it the
# hub has not heard the blind arrive, and may not for hours (a blind that missed the command
# leaves the target standing), so the cover stops saying "opening" or "closing". The
# dashboard card uses the same window (MOVE_WINDOW_MS). Single-rail Den shades took 55-90 s
# to report a full open or close on 2026-10-15.
MOVE_WINDOW = MOVE_ATTEMPTS * (MOVE_TIMEOUT + MOVE_REPORT_WAIT)
# How far short of its goal, in percent, a rail still counts as arrived: two Office shades
# sent from 0 to 25 reported 25 and 24 (docs/NORMAN_API.md), so a shade sent to 25 again
# from 24 may have nothing to move and nothing new to report.
ARRIVAL_TOLERANCE = 1
# What a blind that ignored every attempt fires, besides a warning in the log: an event
# automations can trigger on.
EVENT_COMMAND_FAILED = f"{DOMAIN}_command_failed"

# Minimum gap between two `control` sends. The hub has one radio and transmits to blinds
# one at a time: a Best Privacy script that fired all thirteen blinds in the same second
# (diagnostics of 2026-09-21, every request stamped 1790018526) had the hub serialise them
# ~333 ms apart, ack every one with Error 0, store every target -- and eleven of thirteen
# blinds never moved, having missed their transmission. Pacing the sends fixes it. The
# threshold was measured on real hardware twice, and the two tests disagreed: sending
# the thirteen commands by hand, 1.0-1.2 s still lost a few and 1.3 s got them all; but the
# same house running the scene through a Home Assistant automation kept losing a blind now
# and then at 1.3 s, so the hand test was the easier case. At 1.5 s several consecutive
# whole-house runs dropped nothing -- but longer use at 1.5 s still lost a command from time
# to time, so the default is 1.6 s. A tenth of a second per blind costs about a second and a
# half on a whole-house scene, which buys nothing against a failure mode that is silent when
# it happens.
# Sends take turns in a queue and are spaced by this gap, so a burst of commands takes
# (n * this) seconds to dispatch rather than colliding. A stop goes to the front, and a
# command whose blinds were taken over while it waited is dropped at its turn
# (api._ControlQueue). Hubs differ -- more blinds, longer range, a different radio
# environment -- so this is the default for a user-configurable option rather than a fixed
# constant, applied as soon as it is saved.
DEFAULT_CONTROL_INTERVAL = 1.6
# Bounds offered in the options flow. The floor is the hub's own observed serialisation rate
# (~333 ms), below which pacing cannot help; the ceiling keeps a mistyped value from making a
# whole-house scene take minutes -- at 5 s, thirteen blinds already take over a minute. A
# value outside the range falls back to the default.
MIN_CONTROL_INTERVAL = 0.3
MAX_CONTROL_INTERVAL = 5.0
CONF_CONTROL_INTERVAL = "control_interval"

# A "Norman Shades" entry in Home Assistant's sidebar (frontend.py registers it), so every
# blind is there without building a dashboard. On by default; with several hubs each gets its
# own entry. Changing it brings the sidebar in line at once, without reloading the entry.
CONF_SHOW_SIDEBAR_PANEL = "show_sidebar_panel"
DEFAULT_SHOW_SIDEBAR_PANEL = True

# The view behind the sidebar page: a photograph of a place for the hour and the weather, its
# sky and water moving, with the card laid over it as frosted glass and every window looking
# out on it (www/norman-view.js; the photographs are in www/view). The places are the ones
# there are photographs of; "none" keeps the page the plain card. The view moves unless motion
# is turned off, and follows the weather entity named here, or one it finds itself; the page
# shows that entity's weather at the top, its temperature, conditions and forecast, unless the
# weather is turned off (the option "Show the weather", stored under the key it had when it
# turned off only the forecast). All four reach the page through the panel's config, so a
# change shows at once, without a reload.
CONF_SIDEBAR_VIEW = "sidebar_view"
SIDEBAR_VIEW_NONE = "none"
SIDEBAR_VIEWS = ("coast", "lake")
DEFAULT_SIDEBAR_VIEW = "coast"
CONF_SIDEBAR_VIEW_MOTION = "sidebar_view_motion"
DEFAULT_SIDEBAR_VIEW_MOTION = True
CONF_SIDEBAR_VIEW_FORECAST = "sidebar_view_forecast"
DEFAULT_SIDEBAR_VIEW_FORECAST = True
CONF_SIDEBAR_VIEW_WEATHER = "sidebar_view_weather"
# Who took the photographs the view shows. NOTICE credits every one, and the view option's
# description in the options form links to it; the page itself carries no credit.
PHOTO_CREDITS_URL = "https://github.com/kedube/ha-norman/blob/main/NOTICE"

# Pairing. `{"PairingMode": 5}` on control opens the hub's pairing window; status then
# reports `PairingMode: 5` for ten minutes (22:08:47 to 22:18:48 on 2026-09-18) and 0 after.
# The hub refused it with Error 8 while sweeping its blinds, and with Error 10 in an
# earlier capture. The rest of the app's pairing flow (SearchForPeripheral, room discovery,
# remote pairing) is not modelled: only the window is exposed.
HUB_CMD_PAIRING_MODE = "PairingMode"
HUB_PAIRING_START = 5

# Seconds to wait after the notification stream drops before reconnecting.
RECONNECT_INTERVAL = 15
# Max seconds to hold a single notification long-poll open before cycling it. The hub
# silently stops delivering events on very old connections, so they are recycled.
NOTIF_MAX_DURATION = 300

# Bytes read per chunk from the notification stream.
READ_CHUNK_SIZE = 1024
# Upper bound on buffered, not-yet-parsed notification bytes. A hub that never closes a JSON
# object would otherwise grow the buffer without limit.
NOTIF_MAX_BUFFER = 64 * 1024

# Raw hub traffic kept for diagnostics: number of exchanges and max bytes per body.
# Each command produces about four exchanges -- the control call, the notification it
# provokes, and the status reads that follow -- so a scene covering a whole house produces
# four times the blind count, and the commands are paced seconds apart on top of that. At 50
# a thirteen-blind scene overflowed the buffer before the user could download it, hiding the
# very run they were trying to report (2026-09-21). 200 holds a thirteen-blind scene, its
# watchdog retries a minute later, and the routine traffic around both, for a report of
# roughly half a megabyte -- the point past which a diagnostics file stops being something
# a user can attach to an issue.
TRAFFIC_MAX_EXCHANGES = 200
TRAFFIC_BODY_LIMIT = 16 * 1024
# Separate, much larger limit for the last full response per endpoint. Those are kept
# unclipped on purpose -- a truncated GetAllPeripheral is exactly the payload a "please
# support my blind" report needs in full -- so the 16 KB body limit must not apply. They
# still need *a* bound: the endpoint count is fixed and small (five), so the worst case here
# is five times this, and 256 KB comfortably holds the largest real payload (a thirteen-blind
# GetAllPeripheral runs about 55 KB) without letting a malformed multi-megabyte body sit in
# memory for the life of the entry.
TRAFFIC_LATEST_RAW_LIMIT = 256 * 1024

# Keys the hub sends that identify the home or network rather than a blind. Redacted from
# diagnostics and from the get_hub_data response wherever they appear, including inside raw
# bodies. Seen in real captures: GeoLoc carries the hub's latitude/longitude; WiFiSSID the
# network name; ThingName and NetworkID identify the hub; CustomDeviceName is user-chosen.
# Every field the hub has been observed to send, so anything outside these sets is new (a
# firmware change, or a product nobody has captured). Logged once each at debug level by the
# coordinator; see docs/NORMAN_API.md, "Observed fields". Membership here does NOT mean the
# integration reads a field, only that its existence is accounted for.
KNOWN_HUB_FIELDS = frozenset(
    {
        # identity and firmware
        "ThingName",
        "Model",
        "FirmwareVersion",
        "FirmwareId",
        "FirmwareCode",
        "DeviceType",
        "CustomDeviceName",
        # network and location
        "WiFiSSID",
        "WiFiRSSI",
        "NetworkID",
        "TimeZone",
        "GeoLoc",
        # state and housekeeping
        "OTA",
        "PairingMode",
        "CleanPairing",
        "StatusRequest",
        "ReportBatteryLevel",
        "TotalSegment",
        "Segment",
        "Error",
        "Timestamp",
        "RequestTimestamp",
        "TaskID",
        # nested inside GeoLoc / RoomList entries
        "Latitude",
        "Longitude",
        "Icon",
        "Color",
        # payload containers
        "Peripherals",
        "RoomList",
        "SceneGroupList",
        "SceneList",
        "ScheduleList",
        "status",
        "results",
    }
)

KNOWN_SCENE_FIELDS = frozenset(
    {"SceneID", "SceneName", "Icon", "Color", "Sorting", "PeripheralList"}
)

KNOWN_SCENE_TARGET_FIELDS = frozenset(
    {
        "PeripheralUID",
        "Position",
        "BottomRailPosition",
        "MiddleRailPosition",
        "ModuleType",
        "ModuleDetail",
    }
)

KNOWN_SCENE_GROUP_FIELDS = frozenset(
    {"SceneGroupID", "SceneGroupName", "Icon", "Color", "Sorting", "SceneList"}
)

KNOWN_SCENE_GROUP_ITEM_FIELDS = frozenset({"RoomID", "SceneID", "SceneName"})

KNOWN_PERIPHERAL_FIELDS = frozenset(
    {
        # identity and placement
        "PeripheralUID",
        "PeripheralName",
        "RoomID",
        "GroupID",
        "GroupList",
        "PeripheralList",
        "RoomName",
        "GroupName",
        "Sorting",
        "ModuleType",
        "ModuleDetail",
        # state
        "BottomRailPosition",
        "MiddleRailPosition",
        "TargetBottomRailPosition",
        "TargetMiddleRailPosition",
        "BatteryVoltage",
        "RssiMean",
        "PacketReceiveRate",
        "StallCurrent",
        "FirmwareVersion",
        "RfFirmwareVersion",
        "Timestamp",
        # SmartDrape only (ModuleType 80): the side the drape stacks to ("left"; read from
        # the device list, see MSD_STACK_SIDES), and a status code seen as 0 (not read).
        "MSDStackType",
        "MsdStatus",
        # Known from the Norman app's parsers rather than seen from a hub: a Shutter's
        # louvers (Position / TargetPosition, read), the split-panel pair no product in the
        # app uses yet, a louver angle, and the MRS2 roller's counterpart of MsdStatus.
        "Position",
        "TargetPosition",
        "Position1",
        "Position2",
        "TargetPosition1",
        "TargetPosition2",
        "Angle",
        "Mrs2Status",
        # Roller shades (ModuleType 48, issue #5): two status codes seen as 0 in status and
        # as 15 / 1 in the registration record. Not read; their meaning is unknown.
        "SpeedInformation",
        "CalibrationState",
        # the command vocabulary advertised by registration
        "RequestModuleInfo",
        "Switch",
        "MotorStop",
        "Favorite",
        "Calibration",
        "ConfigToScene",
        "SetToScene",
        "CleanAllScene",
        "SetMotorToTopLimit",
        "SetMotorToBottomLimit",
        "MotorFineTuneToUp",
        "MotorFineTuneToDown",
        "SetTopLimit",
        "CleanTopLimit",
        "SetBottomLimit",
        "CleanBottomLimit",
        "SetMiddleLimit",
        "CleanMiddleLimit",
        "CleanRfPairing",
        "CleanAllPosition",
        "CleanErrorCode",
        "MotorSpeedAdjust",
        "ReverseMotorDirection",
        "StopSensorSwitch",
        "SmartDialSwitch",
        "FindTop",
        "RailSpacing",
        "RailSpacingDefault",
        "RailSpacingIncrease",
        "RailSpacingDecrease",
    }
)

SENSITIVE_HUB_KEYS = frozenset(
    {
        "ThingName",
        "GeoLoc",
        "Latitude",
        "Longitude",
        "WiFiSSID",
        "NetworkID",
        "TimeZone",
        "CustomDeviceName",
    }
)

# Motor verbs are fields on the control call; the Norman app sends 170 (0xAA) as the value
# of every "do it now" verb (MotorStop, MotorFineTuneToUp/Down, SetMotorToTopLimit, ...) and 0
# for configuration verbs (FindTop, SetTopLimit, Calibration, ...). Captured from the app.
HUB_COMMAND_TRIGGER = 170
HUB_COMMAND_SETTING = 0
HUB_CMD_STOP = "MotorStop"
# Stop and the two jogs take PeripheralUID (one blind, as the app sends them), RoomID (every
# blind in a room) or no address (every blind on the hub); the broader two were confirmed by
# direct tests on 2026-10-10, not captured from the app.
HUB_CMD_JOG_UP = "MotorFineTuneToUp"
HUB_CMD_JOG_DOWN = "MotorFineTuneToDown"
# The two motor routines on a blind's Advanced Settings page in the Norman app (ShadeAuto
# 0.8.33, decoded 2026-10-21): each is one request by PeripheralUID with the value 0, sent
# once the user confirms there is nothing in the way, and the app then waits only for the
# hub's reply. The page lists them by ModuleType: Calibration for every type the app knows
# but the SmartDrape, and Find Top for the dual-rail cellular shade alone -- also the only
# type whose registration record advertises FindTop (docs/NORMAN_API.md, "Control verbs").
HUB_CMD_CALIBRATION = "Calibration"
HUB_CMD_FIND_TOP = "FindTop"
CALIBRATION_MODULE_TYPES: frozenset[int] = frozenset({1, 32, 33, 48, 49})
FIND_TOP_MODULE_TYPES: frozenset[int] = frozenset({33})
# SetMotorToTopLimit / SetMotorToBottomLimit deliberately have no constant here. They are
# hold-to-run signals, not one-shot moves (the app repeats them every ~0.3 s while its
# control is held), so nothing in the integration sends them; send_hub_command takes the
# raw verb name for anyone who wants to. See docs/NORMAN_API.md, "Control verbs".
# Confirmed in both forms against a real hub: {"Favorite": 0, "PeripheralUID": ...} moves one
# blind to its stored favorite, and the RoomID form moves a whole room. Note the hub answers
# Error 0 and keeps reporting the old position while the blind travels (~30 s on a large
# shade), so a command that looks ignored may simply still be running.
HUB_CMD_FAVORITE = "Favorite"
# Switch is the open/close verb behind the app's Best View / Best Privacy buttons. It is
# addressed by RoomID (a room), RoomID + GroupID (one blind), or nothing at all (the whole
# hub) -- never by PeripheralUID alone. It sets BOTH rails: close is bottom 0 / middle 100.
# A PerfectSheer's vanes close for both: close is 0 / 0 and open 100 / 0 (issue #6).
HUB_CMD_SWITCH = "Switch"
HUB_SWITCH_OPEN = 1
HUB_SWITCH_CLOSE = 0
# The hub's report-in verbs. With PeripheralUID, StatusRequest asks one blind; without
# an address, it reached all thirteen blinds on one hub within two minutes without moving
# any. RoomID did not constrain StatusRequest, so room refresh addresses each blind in
# turn. ReportBatteryLevel is the Norman app's separate battery report: hub and room forms
# are known, but a PeripheralUID did not constrain it in a direct test. It has closed both
# roller and two-rail cellular shades; it must never be used by status refresh. A blind
# that reports in advances its Timestamp and generates a PeripheralList notification.
HUB_CMD_REQUEST_STATUS = "StatusRequest"
HUB_CMD_REPORT_BATTERY = "ReportBatteryLevel"
# Running a scene saved on the hub (docs/NORMAN_API.md, "Run a saved scene"). A room scene is
# {"RoomID": R, "SetToScene": S}, S the scene's SceneID as a number although the hub stores
# it as a string; tested on 2026-10-11, both of the scene's blinds went to its positions and
# no other blind moved. A scene group is {"SceneGroupID": "<uuid>"} with no RoomID; in its one
# test a member blind's target changed but the blind never moved, so every blind a scene
# sends is watched afterwards. Both are the app library's own builders.
HUB_CMD_SET_TO_SCENE = "SetToScene"
HUB_CMD_SCENE_GROUP = "SceneGroupID"

# Error 2 on a position command. Observed on 2026-09-18: every move sent while the hub was
# sweeping its blinds after three refresh taps (a ~50 s window) answered Error 2, and the
# identical moves a minute later answered 0. A StatusRequest sent mid-sweep still answered 0,
# so it is not a blanket "busy" -- but it is the only code the hub has ever returned for a
# move, and waiting cured it. A move -- a position, louvers, a preset or a scene -- is therefore
# retried a few times, spaced out, before the error reaches the user. A stop or a jog is not:
# seconds late, either acts after the moment has passed. Diagnostics record every attempt.
HUB_ERROR_BUSY = 2
HUB_BUSY_RETRIES = 3
HUB_BUSY_RETRY_DELAY = 5.0

# A blind is disconnected once the hub has not heard from it for 86400 s, the constant in
# the Norman app's isDisconnectPeripheral:withHub: check. The connection binary sensor
# applies it to the hub's own last-heard time. The app's display can disagree:
# its copy of those times lags the hub's (2026-10-12: a phone listed all 13 blinds as
# disconnected, a computer 3, and by the hub's times none was; docs/NORMAN_API.md).
UNRESPONSIVE_AFTER = timedelta(hours=24)

# Cover types, derived from the hub's ModuleType and ModuleDetail. The Norman app (ShadeAuto
# 0.8.33, decoded 2026-09-29) knows exactly six ModuleTypes, and decides from the pair which
# sliders a blind gets (its getPositionTypes) and what it is called:
#   1        Shutter (MS4). Driven by one louver field, Position 0-7, not by the rails.
#   32       Cellular Shade (MCS). ModuleDetail 3-5 get two sliders (a top-down/bottom-up
#            shade); 0 and 2 one. 32/2 is verified on real hardware: middle rail always 0.
#   33       Cellular Shade, dual (DMCS), ModuleDetail 3-5: two rails for its two fabrics.
#   48, 49   The roller family (MRS1, MRS2), named by ModuleDetail: 1 Roller Shade and
#            2 Roman Shade (one rail), 3 PerfectSheer (the rail plus a vane control on the
#            middle rail). 48/1 confirmed as a roller shade in issue #2, 48/3 as a
#            PerfectSheer in issue #6.
#   80       SmartDrape (MSD), ModuleDetail 1. Bottom rail = how far the drape is drawn,
#            middle rail = vane tilt in seven stops (MSD_VANE_STOPS). Seen in issue #2.
# A two-rail shade's rails hang one above the other and carry each other when they would
# cross; a drape's two values are independent motions; a PerfectSheer's vanes open only
# with the shade fully down (rails_to_send in coordinator.py).
# Unknown types fall back to two-rail -- the safer default, since a two-rail blind driven as
# single-rail would leave its middle rail unreachable -- and are logged once so the hub payload
# can be reported. The fallback is not free on a single-rail product: Best Privacy and
# Best View record a middle-rail target of 100 (see HUB_CMD_SWITCH) that such a blind never
# reports, so one already at the preset never looks arrived, and the move watchdog resends it
# and then gives up. That is how the roller shades in issue #2 were found.
COVER_TYPE_TWO_RAIL = "two_rail"
COVER_TYPE_SINGLE_RAIL = "single_rail"
COVER_TYPE_DRAPE = "drape"
COVER_TYPE_SHEER = "sheer"
COVER_TYPE_SHUTTER = "shutter"
MODULE_TYPE_COVER_TYPES: dict[int, str] = {
    1: COVER_TYPE_SHUTTER,
    32: COVER_TYPE_SINGLE_RAIL,
    33: COVER_TYPE_TWO_RAIL,
    48: COVER_TYPE_SINGLE_RAIL,
    49: COVER_TYPE_SINGLE_RAIL,
    80: COVER_TYPE_DRAPE,
}
# Where the ModuleDetail changes what the ModuleType alone would give.
MODULE_DETAIL_COVER_TYPES: dict[tuple[int, int], str] = {
    (32, 3): COVER_TYPE_TWO_RAIL,
    (32, 4): COVER_TYPE_TWO_RAIL,
    (32, 5): COVER_TYPE_TWO_RAIL,
    (48, 3): COVER_TYPE_SHEER,
    (49, 3): COVER_TYPE_SHEER,
}
DEFAULT_COVER_TYPE = COVER_TYPE_TWO_RAIL

# The cover types a single room- or hub-wide position request may reach. The hub takes
# `RoomID` (or no address at all) with both rail fields and sends every blind in scope the
# same pair: confirmed on 2026-10-10 on two-rail cellular shades in one room and single-rail
# ones across the hub (docs/NORMAN_API.md, "Room-wide and hub-wide control"). What the same
# request does to a SmartDrape's vanes, a PerfectSheer's or a Shutter's louvers is unknown, so
# a room holding one of those is moved one blind at a time instead.
ROOM_POSITION_TYPES: frozenset[str] = frozenset({COVER_TYPE_SINGLE_RAIL, COVER_TYPE_TWO_RAIL})
# The middle rail a room request carries when nothing in scope has one. It still has to be
# sent (see ROOM_POSITION_TYPES), and 100 is what the hub's own Best privacy and Best view
# record for every blind, single-rail ones included -- and what the hub-wide test moved the
# single-rail den shades with.
ROOM_MIDDLE_WITHOUT_TWO_RAIL = 100

# A SmartDrape's vanes take seven positions and nothing else: the app sends only these
# values for its seven-stop vane slider, and draws them symmetrically -- 0 and 100 fully
# closed, tilted opposite ways, and 50 fully open (its convertMSDSliderValue: and vane
# images). The cover's tilt is how open the vanes are, which folds the two closed ends onto
# 0; a tilt the integration sends closes them towards 100, the side Best Privacy uses.
MSD_VANE_STOPS: tuple[int, ...] = (0, 17, 33, 50, 66, 83, 100)
MSD_VANE_OPEN_STOP = 3  # index of 50 in MSD_VANE_STOPS

# The side a SmartDrape gathers to when it is open, from the device list's MSDStackType. The
# hub in issue #2 sent the name ("left"); the app's own table numbers them 1 left, 2 split
# (half to each side) and 3 right, so both spellings are read.
MSD_STACK_SIDES: dict[str, str] = {
    "left": "left",
    "1": "left",
    "split": "split",
    "2": "split",
    "right": "right",
    "3": "right",
}

# A Shutter's louvers: Position 0-7. From the app's calibration steps and louver drawings,
# 7 is fully closed ("Fully Close"), the louvers move down through 3, horizontal and fully
# open, to 0, the furthest they tilt the other way -- which still lets light through. On
# PerfectTilt shutters (issue #7) 7 is shut with the louvers tilted up, and 3 horizontal.
SHUTTER_CLOSED = 7
SHUTTER_OPEN = 3
HUB_CMD_SHUTTER_POSITION = "Position"
# The cover's tilt for each Position, 0 to 7: the louvers' whole turn, 0 shut (7), 50
# horizontal (3) and 100 turned as far as they go the other way (0), as issue #7 asked. Four
# steps lie between shut and horizontal and three beyond it, so the steps are 12.5 apart on
# one side and a third of 50 on the other. A tilt sent is the Position nearest it. The card
# keeps the same table (LOUVER_TILTS).
SHUTTER_TILTS: tuple[int, ...] = (100, 83, 67, 50, 38, 25, 13, 0)

ATTR_TARGET_POSITION = "target_position"
ATTR_TARGET_TILT = "target_tilt"
ATTR_LOUVER_POSITION = "louver_position"  # a Shutter's raw Position, 0-7
ATTR_STACK = "stack"  # the side a SmartDrape gathers to: left, right or split
ATTR_STEP = "step"

SERVICE_NUDGE_POSITION = "nudge_position"
SERVICE_NUDGE_TILT = "nudge_tilt"
SERVICE_GET_HUB_DATA = "get_hub_data"
SERVICE_SEND_HUB_COMMAND = "send_hub_command"
SERVICE_ROOM_COMMAND = "room_command"
ATTR_ROOM = "room"
ATTR_COMMAND = "command"
# norman.room_command's alternative to a room: these blinds' covers, and no others. The
# dashboard card sends the blinds it shows under a heading, so a preset or a stop reaches
# exactly those, whatever Home Assistant area they have been put in since.
ATTR_BLINDS = "blinds"

# The three presets the Norman app's room screen offers, and the control fields each sends.
# Captured from the app (docs/NORMAN_API.md, "Room-wide and hub-wide control"):
# Switch sets BOTH rails to a fixed pair: 0 -> bottom 0 / middle 100, 1 -> both 100. That is
# what makes "best privacy" meaningful on a day/night shade -- the middle rail goes fully up,
# stacking away the light-filtering sheer that hangs above it, and the bottom rail fully down,
# drawing the blackout below it across the window. Verified on hardware. A PerfectSheer gets
# 0 / 0 and 100 / 0 instead, its vanes closed both times (verified on hardware, issue #6).
ROOM_PRESETS: dict[str, dict[str, int]] = {
    "best_privacy": {"Switch": 0},
    "best_view": {"Switch": 1},
    "favorite": {"Favorite": HUB_COMMAND_SETTING},
}

# norman.room_command's commands: the presets, refresh and stop. Refresh has no fields of its
# own: services.py hands it to the coordinator, which sends StatusRequest -- one unscoped
# request for the hub, or one per blind in a room. Never ReportBatteryLevel, which has closed
# shades on real hardware and is sent only by the Report battery levels buttons. Stop is
# MotorStop, as the room's and the hub's Stop buttons send it: one request for a room or for
# the whole hub, which the hub carries to each blind.
ROOM_COMMAND_REFRESH = "refresh"
ROOM_COMMAND_STOP = "stop"
ROOM_COMMANDS: tuple[str, ...] = (*ROOM_PRESETS, ROOM_COMMAND_REFRESH, ROOM_COMMAND_STOP)

# Every command works with no room, addressing every blind on the hub. For the three presets
# that is the bare verb with no scope field, which is what the app's "All Rooms" screen sends,
# captured from it; refresh without a room is one unscoped StatusRequest, and stop the
# unscoped MotorStop the hub's All stop button sends.
# None of the three presets is conditioned on rail count: a per-blind capture of a
# single-rail shade shows the app sending Switch 0, Switch 1 and Favorite to it unchanged.
HUB_WIDE_COMMANDS: frozenset[str] = frozenset(ROOM_COMMANDS)
ATTR_CONFIG_ENTRY_ID = "config_entry_id"
ATTR_PERIPHERAL_UID = "peripheral_uid"
ATTR_FIELDS = "fields"
# norman.get_hub_data's opt-in to the blinds' real ids, their serial numbers. Left off, each
# is the alias a diagnostics download gives it, since the response is meant for issues.
ATTR_SHOW_SERIAL_NUMBERS = "show_serial_numbers"
