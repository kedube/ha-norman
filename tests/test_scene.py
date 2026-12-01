"""Tests for the scenes saved on the hub."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
import json
from typing import Any
from unittest.mock import patch

from homeassistant.components.cover import DOMAIN as COVER_DOMAIN
from homeassistant.components.scene import DOMAIN as SCENE_DOMAIN
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_STOP_COVER,
    SERVICE_TURN_ON,
    STATE_UNAVAILABLE,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.norman.const import DOMAIN, HUB_CMD_STOP, MOVE_ATTEMPTS
from custom_components.norman.coordinator import (
    NormanCoordinator,
    hub_identifier,
    room_identifier,
)
from custom_components.norman.diagnostics import async_get_config_entry_diagnostics
from custom_components.norman.models import NormanSceneTarget
from custom_components.norman.parsing import parse_scenes

from .conftest import FakeHub, cover_entity_id, loaded, settle
from .const import UID_BEDROOM, UID_LIVING

LIVING_ROOM = 1
BEDROOM = 2
GROUP_ID = "7c9e6679-7425-40de-944b-e07fc1f90ae7"


def _target(uid: int, bottom: int, middle: int, module_type: int) -> dict[str, str]:
    """One blind in a saved scene, every value a string as the hub stores it."""
    return {
        "PeripheralUID": str(uid),
        "Position": "0",
        "BottomRailPosition": str(bottom),
        "MiddleRailPosition": str(middle),
        "ModuleType": str(module_type),
        "ModuleDetail": "3",
    }


def _scene(scene_id: str, name: str, *targets: dict[str, str]) -> dict[str, Any]:
    return {
        "SceneID": scene_id,
        "SceneName": name,
        "Icon": "life_8",
        "Color": "",
        "Sorting": "1",
        "PeripheralList": list(targets),
    }


def _save_scenes(fake_hub: FakeHub) -> None:
    """A scene in each room -- both numbered 1, as the hub numbers them per room -- and a
    group of the two."""
    rooms = fake_hub.devices["results"]["RoomList"]
    rooms[0]["SceneList"] = [_scene("1", "Evening", _target(UID_LIVING, 0, 90, 33))]
    rooms[1]["SceneList"] = [_scene("1", "Night", _target(UID_BEDROOM, 100, 0, 32))]
    fake_hub.devices["results"]["SceneGroupList"] = [
        {
            "SceneGroupID": GROUP_ID,
            "SceneGroupName": "Bedtime",
            "Icon": "",
            "Color": "",
            "Sorting": "1",
            "SceneList": [
                {"RoomID": "1", "SceneID": "1", "SceneName": "Evening"},
                {"RoomID": "2", "SceneID": "1"},
            ],
        }
    ]


@pytest.fixture
async def with_scenes(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fake_hub: FakeHub,
    notifications: asyncio.Queue,
) -> AsyncGenerator[MockConfigEntry]:
    """The fake hub with two room scenes and a scene group saved on it."""
    _save_scenes(fake_hub)
    async with loaded(hass, mock_config_entry) as entry:
        yield entry


def _entity_id(hass: HomeAssistant, entry: MockConfigEntry, unique_suffix: str) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(
        SCENE_DOMAIN, DOMAIN, f"{entry.entry_id}_{unique_suffix}"
    )
    assert entity_id is not None, unique_suffix
    return entity_id


async def _run(hass: HomeAssistant, entity_id: str) -> None:
    await hass.services.async_call(
        SCENE_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: entity_id}, blocking=True
    )


def _stripped(call: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in call.items() if k not in ("Timestamp", "TaskID")}


# --- reading ---------------------------------------------------------------------------------


def test_scenes_are_parsed_from_the_strings_the_hub_stores() -> None:
    """Ids and positions arrive as strings; a scene or group that cannot be run is left out."""
    tree = {
        "results": {
            "RoomList": [
                {
                    "RoomID": "29550",
                    "SceneList": [
                        _scene("1", "Home Assistant", _target(1001, 0, 90, 33)),
                        _scene("x", "No number"),
                        "not a scene",
                    ],
                }
            ],
            "SceneGroupList": [
                {"SceneGroupName": "No id", "SceneList": []},
                {"SceneGroupID": GROUP_ID, "SceneList": [{"RoomID": "29550", "SceneID": "1"}]},
            ],
        }
    }
    scenes, groups = parse_scenes(tree)

    assert list(scenes) == ["29550_1"]
    scene = scenes["29550_1"]
    assert (scene.room_id, scene.scene_id, scene.name) == (29550, 1, "Home Assistant")
    assert scene.targets == {1001: NormanSceneTarget(bottom=0, middle=90, position=0)}
    assert list(groups) == [GROUP_ID]
    assert groups[GROUP_ID].scene_keys == ["29550_1"]
    assert groups[GROUP_ID].name == "", "named by its entity's translation instead"


async def test_room_scenes_go_on_their_rooms_and_groups_on_the_hub(
    hass: HomeAssistant, with_scenes: MockConfigEntry
) -> None:
    """A room scene sits with its room's presets; a group spans rooms, so it is the hub's."""
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    expected = {
        f"{LIVING_ROOM}_scene_1": room_identifier(with_scenes, LIVING_ROOM),
        f"{BEDROOM}_scene_1": room_identifier(with_scenes, BEDROOM),
        f"scene_group_{GROUP_ID}": hub_identifier(with_scenes),
    }
    for suffix, identifier in expected.items():
        entity = entities.async_get(_entity_id(hass, with_scenes, suffix))
        assert entity is not None and entity.device_id is not None
        device = devices.async_get(entity.device_id)
        assert device is not None and (DOMAIN, identifier) in device.identifiers, suffix

    evening = hass.states.get(_entity_id(hass, with_scenes, f"{LIVING_ROOM}_scene_1"))
    assert evening.attributes["friendly_name"] == "Living Room Evening"
    group = hass.states.get(_entity_id(hass, with_scenes, f"scene_group_{GROUP_ID}"))
    assert group.attributes["friendly_name"].endswith("Bedtime")


async def test_room_scenes_and_scene_groups_are_told_apart_in_the_registry(
    hass: HomeAssistant, with_scenes: MockConfigEntry
) -> None:
    """The dashboard card reads the registry, which carries no unique id: the key is how it
    tells a room's scenes from a scene group, which belongs to no single room."""
    entities = er.async_get(hass)
    room = entities.async_get(_entity_id(hass, with_scenes, f"{LIVING_ROOM}_scene_1"))
    group = entities.async_get(_entity_id(hass, with_scenes, f"scene_group_{GROUP_ID}"))
    assert room is not None and room.translation_key == "room_scene"
    assert group is not None and group.translation_key == "scene_group"


async def test_a_scene_saved_without_a_name_is_called_a_scene(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fake_hub: FakeHub,
    notifications: asyncio.Queue,
) -> None:
    _save_scenes(fake_hub)
    fake_hub.devices["results"]["RoomList"][0]["SceneList"][0]["SceneName"] = ""
    del fake_hub.devices["results"]["SceneGroupList"][0]["SceneGroupName"]
    async with loaded(hass, mock_config_entry) as entry:
        scene = hass.states.get(_entity_id(hass, entry, f"{LIVING_ROOM}_scene_1"))
        group = hass.states.get(_entity_id(hass, entry, f"scene_group_{GROUP_ID}"))
        assert scene.attributes["friendly_name"] == "Living Room Scene"
        assert group.attributes["friendly_name"].endswith("Scene group")


async def test_a_hub_without_scenes_has_none(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    assert not hass.states.async_entity_ids(SCENE_DOMAIN)


# --- running -------------------------------------------------------------------------------


async def test_a_room_scene_runs_in_one_request(
    hass: HomeAssistant, with_scenes: MockConfigEntry, fake_hub: FakeHub
) -> None:
    """The app's own request, with the scene's id as a number; each blind is then watched."""
    coordinator: NormanCoordinator = with_scenes.runtime_data
    before = len(fake_hub.control_calls)

    await _run(hass, _entity_id(hass, with_scenes, f"{LIVING_ROOM}_scene_1"))

    sent = [_stripped(call) for call in fake_hub.control_calls[before:]]
    assert sent == [{"RoomID": LIVING_ROOM, "SetToScene": 1}]
    # Recorded where the scene sends the blind, so a command right behind it keeps the
    # scene's other rail, and watched until the blind reports it went.
    assert coordinator.commanded_rails(UID_LIVING) == (0, 90)
    assert UID_LIVING in coordinator._move_watchers
    assert UID_BEDROOM not in coordinator._move_watchers


async def test_a_blind_that_misses_a_scene_is_sent_its_own_position(
    hass: HomeAssistant,
    with_scenes: MockConfigEntry,
    fake_hub: FakeHub,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Not the scene again: the position the scene stored for that one blind."""
    coordinator: NormanCoordinator = with_scenes.runtime_data
    with (
        patch("custom_components.norman.moves.MOVE_TIMEOUT", 0),
        patch("custom_components.norman.moves.MOVE_REPORT_WAIT", 0),
    ):
        await _run(hass, _entity_id(hass, with_scenes, f"{LIVING_ROOM}_scene_1"))
        if task := coordinator._move_watchers.get(UID_LIVING):
            await task
        await hass.async_block_till_done()

    sent = [_stripped(call) for call in fake_hub.control_calls]
    assert [call for call in sent if "SetToScene" in call] == [
        {"RoomID": LIVING_ROOM, "SetToScene": 1}
    ]
    resent = [call for call in sent if "BottomRailPosition" in call]
    assert resent == [
        {"PeripheralUID": UID_LIVING, "BottomRailPosition": 0, "MiddleRailPosition": 90}
    ] * (MOVE_ATTEMPTS - 1)
    assert f"Living Drape did not move after {MOVE_ATTEMPTS} attempts" in caplog.text


async def test_a_blind_already_at_the_scene_is_left_alone(
    hass: HomeAssistant, with_scenes: MockConfigEntry, fake_hub: FakeHub
) -> None:
    coordinator: NormanCoordinator = with_scenes.runtime_data
    fake_hub.set_position(UID_LIVING, bottom=0, middle=90)
    await coordinator.async_refresh()

    with (
        patch("custom_components.norman.moves.MOVE_TIMEOUT", 0),
        patch("custom_components.norman.moves.MOVE_REPORT_WAIT", 0),
    ):
        await _run(hass, _entity_id(hass, with_scenes, f"{LIVING_ROOM}_scene_1"))
        if task := coordinator._move_watchers.get(UID_LIVING):
            await task
        await hass.async_block_till_done()

    assert [_stripped(call) for call in fake_hub.control_calls] == [
        {"RoomID": LIVING_ROOM, "SetToScene": 1}
    ]


async def test_a_scene_group_runs_in_one_request_and_watches_every_member(
    hass: HomeAssistant, with_scenes: MockConfigEntry, fake_hub: FakeHub
) -> None:
    """In its one test a group left a member unmoved, so every member blind is watched."""
    coordinator: NormanCoordinator = with_scenes.runtime_data
    before = len(fake_hub.control_calls)

    await _run(hass, _entity_id(hass, with_scenes, f"scene_group_{GROUP_ID}"))

    sent = [_stripped(call) for call in fake_hub.control_calls[before:]]
    assert sent == [{"SceneGroupID": GROUP_ID}], "no RoomID: the group is the scope"
    assert {UID_LIVING, UID_BEDROOM} <= set(coordinator._move_watchers)
    assert coordinator.commanded_rails(UID_LIVING) == (0, 90)
    assert coordinator.commanded_rails(UID_BEDROOM)[0] == 100


async def test_a_scene_the_hub_rejects_names_the_scene(
    hass: HomeAssistant, with_scenes: MockConfigEntry, fake_hub: FakeHub
) -> None:
    coordinator: NormanCoordinator = with_scenes.runtime_data
    fake_hub.control_response = {"Error": 9}
    with pytest.raises(HomeAssistantError, match="Failed to run the scene Evening"):
        await _run(hass, _entity_id(hass, with_scenes, f"{LIVING_ROOM}_scene_1"))
    assert coordinator.commanded_rails(UID_LIVING) is None, "a refused scene is not kept"
    assert UID_LIVING not in coordinator._move_watchers


async def test_a_scene_replaces_a_move_in_flight(
    hass: HomeAssistant, with_scenes: MockConfigEntry
) -> None:
    """Left running, the old move's watch would undo the scene."""
    coordinator: NormanCoordinator = with_scenes.runtime_data
    await coordinator.async_move_blind(UID_LIVING, 70, None)
    move_watch = coordinator._move_watchers[UID_LIVING]

    await _run(hass, _entity_id(hass, with_scenes, f"{LIVING_ROOM}_scene_1"))
    await hass.async_block_till_done()

    assert move_watch.cancelled()
    assert coordinator.commanded_rails(UID_LIVING) == (0, 90)


async def test_a_scene_changed_in_the_app_since_it_was_read_is_not_undone(
    hass: HomeAssistant, with_scenes: MockConfigEntry, fake_hub: FakeHub
) -> None:
    """The hub runs a scene as it is saved now, which may be newer than the copy last read.

    Each blind is watched for where the hub sent it, not for where the copy says, so a blind
    that went where the scene now says is not sent back to the old positions.
    """
    coordinator: NormanCoordinator = with_scenes.runtime_data
    # Saved again in the app with the drape fully open, and not read since.
    fake_hub.devices["results"]["RoomList"][0]["SceneList"] = [
        _scene("1", "Evening", _target(UID_LIVING, 100, 100, 33))
    ]
    orig = fake_hub._control

    async def _hub(method, url, data):  # noqa: ANN001
        body = json.loads(data) if isinstance(data, str | bytes) else data
        rails = None
        if "SetToScene" in body:  # run as saved now
            rails = (100, 100)
        elif body.get("PeripheralUID") == UID_LIVING and "BottomRailPosition" in body:
            rails = (body["BottomRailPosition"], body["MiddleRailPosition"])
        if rails is not None:  # the drape goes there, and says so
            fake_hub.set_position(UID_LIVING, bottom=rails[0], middle=rails[1])
            fake_hub.peripheral_status(UID_LIVING)["Timestamp"] += 5
        return await orig(method, url, data)

    with (
        patch.object(fake_hub, "_control", _hub),
        patch("custom_components.norman.moves.MOVE_TIMEOUT", 0),
        patch("custom_components.norman.moves.MOVE_REPORT_WAIT", 0),
    ):
        fake_hub.mock.clear_requests()
        fake_hub._register()
        await _run(hass, _entity_id(hass, with_scenes, f"{LIVING_ROOM}_scene_1"))
        if task := coordinator._move_watchers.get(UID_LIVING):
            await task
        await hass.async_block_till_done()

    assert [_stripped(call) for call in fake_hub.control_calls] == [
        {"RoomID": LIVING_ROOM, "SetToScene": 1}
    ]
    drape = fake_hub.peripheral_status(UID_LIVING)
    assert (drape["BottomRailPosition"], drape["MiddleRailPosition"]) == (100, 100)


# --- following the app ----------------------------------------------------------------------


async def test_scenes_follow_the_app(
    hass: HomeAssistant,
    with_scenes: MockConfigEntry,
    fake_hub: FakeHub,
    notifications: asyncio.Queue,
) -> None:
    """A rename, a new scene and a deleted one all follow the next read of the device list."""
    rooms = fake_hub.devices["results"]["RoomList"]
    rooms[0]["SceneList"][0]["SceneName"] = "Movie night"
    rooms[0]["SceneList"].append(_scene("2", "Morning", _target(UID_LIVING, 100, 100, 33)))
    rooms[1]["SceneList"] = []
    await notifications.put({"UpdateTime": {"scene": 1}, "Timestamp": 1})
    await settle(hass)

    entity_id = _entity_id(hass, with_scenes, f"{LIVING_ROOM}_scene_1")
    renamed = hass.states.get(entity_id)
    assert renamed.attributes["friendly_name"] == "Living Room Movie night"
    # The registry too, which the dashboard card reads: Home Assistant carries the entity's
    # new name into it, without waiting for a restart.
    assert er.async_get(hass).async_get(entity_id).original_name == "Movie night"
    assert hass.states.get(_entity_id(hass, with_scenes, f"{LIVING_ROOM}_scene_2"))
    assert (
        er.async_get(hass).async_get_entity_id(
            SCENE_DOMAIN, DOMAIN, f"{with_scenes.entry_id}_{BEDROOM}_scene_1"
        )
        is None
    )


async def test_a_name_set_in_home_assistant_outlasts_a_rename_in_the_app(
    hass: HomeAssistant,
    with_scenes: MockConfigEntry,
    fake_hub: FakeHub,
    notifications: asyncio.Queue,
) -> None:
    entities = er.async_get(hass)
    entity_id = _entity_id(hass, with_scenes, f"{LIVING_ROOM}_scene_1")
    entities.async_update_entity(entity_id, name="Cinema")
    fake_hub.devices["results"]["RoomList"][0]["SceneList"][0]["SceneName"] = "Movie night"
    await notifications.put({"UpdateTime": {"scene": 1}, "Timestamp": 1})
    await settle(hass)

    entry = entities.async_get(entity_id)
    assert entry.name == "Cinema"
    assert entry.original_name == "Movie night"


async def test_scenes_outlast_an_unreadable_device_list(
    hass: HomeAssistant,
    with_scenes: MockConfigEntry,
    fake_hub: FakeHub,
    notifications: asyncio.Queue,
) -> None:
    """The hub has gone through spells of failing to read its configuration; the scenes stay."""
    fake_hub.devices = {"status": {"code": 1, "error": "Request process fail."}}
    await notifications.put({"UpdateTime": {"room": 1}, "Timestamp": 1})
    await settle(hass)

    state = hass.states.get(_entity_id(hass, with_scenes, f"{LIVING_ROOM}_scene_1"))
    assert state.state != STATE_UNAVAILABLE


async def test_a_scene_deleted_while_home_assistant_was_off_is_removed(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fake_hub: FakeHub,
    notifications: asyncio.Queue,
) -> None:
    mock_config_entry.add_to_hass(hass)
    stale = er.async_get(hass).async_get_or_create(
        SCENE_DOMAIN,
        DOMAIN,
        f"{mock_config_entry.entry_id}_{LIVING_ROOM}_scene_5",
        config_entry=mock_config_entry,
    )
    async with loaded(hass, mock_config_entry):
        assert er.async_get(hass).async_get(stale.entity_id) is None


async def test_scenes_deleted_meanwhile_go_once_the_device_list_is_read(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fake_hub: FakeHub,
    notifications: asyncio.Queue,
) -> None:
    """Every scene deleted while Home Assistant was off, and the hub's first read failed.

    The first good read finds none, as the failed one did; it still clears the old ones away.
    """
    mock_config_entry.add_to_hass(hass)
    stale = er.async_get(hass).async_get_or_create(
        SCENE_DOMAIN,
        DOMAIN,
        f"{mock_config_entry.entry_id}_{LIVING_ROOM}_scene_5",
        config_entry=mock_config_entry,
    )
    devices = fake_hub.devices
    fake_hub.devices = {"status": {"code": 1, "error": "Request process fail."}}
    async with loaded(hass, mock_config_entry) as entry:
        coordinator: NormanCoordinator = entry.runtime_data
        assert er.async_get(hass).async_get(stale.entity_id) is not None
        fake_hub.devices = devices
        coordinator._next_device_info_retry = 0
        await coordinator.async_refresh()
        await hass.async_block_till_done()

        assert coordinator.has_device_list
        assert er.async_get(hass).async_get(stale.entity_id) is None


async def test_diagnostics_include_the_scenes(
    hass: HomeAssistant, with_scenes: MockConfigEntry
) -> None:
    diagnostics = await async_get_config_entry_diagnostics(hass, with_scenes)
    # Blinds are keyed by alias, as in the device list (a blind's id is its serial number).
    living = next(
        alias
        for alias, device in diagnostics["devices"].items()
        if device["name"] == "Living Drape"
    )
    assert diagnostics["scenes"]["1_1"]["targets"][living] == {
        "bottom": 0,
        "middle": 90,
        "position": 0,
    }
    assert diagnostics["scene_groups"][GROUP_ID]["scene_keys"] == ["1_1", "2_1"]


async def test_a_room_holding_only_scenes_is_named_by_the_hub_and_kept(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fake_hub: FakeHub,
    notifications: asyncio.Queue,
) -> None:
    """A room with scenes but no blind takes the hub's name, and cannot be deleted.

    Its scenes' entities live on its device, so deleting it would take them away.
    """
    from custom_components.norman import async_remove_config_entry_device

    fake_hub.devices["results"]["RoomList"].append(
        {
            "RoomID": 7,
            "RoomName": "Den",
            "GroupList": [],
            "SceneList": [_scene("1", "Movie", _target(UID_LIVING, 0, 90, 33))],
        }
    )
    async with loaded(hass, mock_config_entry) as entry:
        scene = _entity_id(hass, entry, "7_scene_1")
        device = dr.async_get(hass).async_get(er.async_get(hass).async_get(scene).device_id)

        assert device.name == "Den"
        assert device.area_id is not None
        assert not await async_remove_config_entry_device(hass, entry, device)


async def test_a_scene_refused_as_busy_is_not_retried_once_its_blind_is_taken_over(
    hass: HomeAssistant, with_scenes: MockConfigEntry, fake_hub: FakeHub
) -> None:
    """A stop for one of the scene's blinds while the hub is waited out drops the retry.

    The hub never ran the refused scene; running it after the stop would move that blind.
    """
    coordinator: NormanCoordinator = with_scenes.runtime_data
    orig = fake_hub._control
    fake_hub.control_responses = [{"Error": 2}]

    async def _stopped_while_busy(method, url, data):  # noqa: ANN001
        body = json.loads(data) if isinstance(data, str | bytes) else data
        if "SetToScene" in body:
            coordinator.async_supersede([UID_LIVING])
        return await orig(method, url, data)

    with (
        patch.object(fake_hub, "_control", _stopped_while_busy),
        patch("custom_components.norman.api.HUB_BUSY_RETRY_DELAY", 0),
    ):
        fake_hub.mock.clear_requests()
        fake_hub._register()
        await _run(hass, _entity_id(hass, with_scenes, f"{LIVING_ROOM}_scene_1"))

    assert len([call for call in fake_hub.control_calls if "SetToScene" in call]) == 1
    assert UID_LIVING not in coordinator._move_watchers


async def _stop(hass: HomeAssistant, entity_id: str) -> None:
    await hass.services.async_call(
        COVER_DOMAIN, SERVICE_STOP_COVER, {ATTR_ENTITY_ID: entity_id}, blocking=True
    )


async def test_a_blind_stopped_while_its_scene_waits_is_left_out_of_it(
    hass: HomeAssistant, with_scenes: MockConfigEntry, fake_hub: FakeHub
) -> None:
    """A scene first waits for a stopped blind to report where it stopped.

    Stopped again meanwhile, that blind stays where the stop left it. The scene's other
    blinds are sent their own positions one by one, since the hub's request for the scene
    would move it too.
    """
    coordinator: NormanCoordinator = with_scenes.runtime_data
    living = cover_entity_id(hass, UID_LIVING)
    await coordinator.async_move_blind(UID_LIVING, 0, None)
    fake_hub.set_position(UID_LIVING, target_bottom=0)  # the hub took the move
    await _stop(hass, living)  # stopped on the way, before it has reported where
    before = len(fake_hub.control_calls)

    with patch("custom_components.norman.moves.MOVE_REPORT_WAIT", 0.5):
        bedtime = hass.async_create_task(
            _run(hass, _entity_id(hass, with_scenes, f"scene_group_{GROUP_ID}"))
        )
        for _ in range(25):
            await asyncio.sleep(0)
        assert not bedtime.done(), "the scene should wait for the stopped blind's report"
        await _stop(hass, living)
        async with asyncio.timeout(5):
            await bedtime
        await hass.async_block_till_done()

    sent = [_stripped(call) for call in fake_hub.control_calls[before:]]
    assert not [call for call in sent if any(key.startswith("SetToScene") for key in call)]
    living_calls = [call for call in sent if call.get("PeripheralUID") == UID_LIVING]
    assert living_calls
    assert all(HUB_CMD_STOP in call for call in living_calls)
    assert any(
        call.get("PeripheralUID") == UID_BEDROOM and call.get("BottomRailPosition") == 100
        for call in sent
    )


async def test_a_blind_stopped_while_its_scene_is_read_back_stays_stopped(
    hass: HomeAssistant, with_scenes: MockConfigEntry, fake_hub: FakeHub
) -> None:
    """A stop that lands while the scene reads the hub back keeps the blind.

    The scene was saved again in the app since it was last read, so the hub sends the blind
    somewhere the copy does not say. Taking the blind back for that would cancel the stop and
    watch the scene's position, sending it again once the stopped blind did not get there.
    """
    coordinator: NormanCoordinator = with_scenes.runtime_data
    fake_hub.devices["results"]["RoomList"][0]["SceneList"] = [
        _scene("1", "Evening", _target(UID_LIVING, 100, 100, 33))
    ]
    orig_control = fake_hub._control
    orig_status = fake_hub._status
    stop: dict[str, int] = {}

    async def _control(method, url, data):  # noqa: ANN001
        body = json.loads(data) if isinstance(data, str | bytes) else data
        if "SetToScene" in body:  # the hub runs the scene as it is saved now
            fake_hub.set_position(UID_LIVING, target_bottom=100, target_middle=100)
        return await orig_control(method, url, data)

    async def _status(method, url, data):  # noqa: ANN001
        sent = any("SetToScene" in call for call in fake_hub.control_calls)
        if sent and not stop:  # stopped while the scene reads the hub back
            stop["serial"] = coordinator.async_supersede([UID_LIVING])
        return await orig_status(method, url, data)

    with (
        patch.object(fake_hub, "_control", _control),
        patch.object(fake_hub, "_status", _status),
    ):
        fake_hub.mock.clear_requests()
        fake_hub._register()
        await _run(hass, _entity_id(hass, with_scenes, f"{LIVING_ROOM}_scene_1"))

    assert stop, "the read-back never happened"
    assert coordinator.holds(UID_LIVING, stop["serial"])
    assert UID_LIVING not in coordinator._move_watchers
    assert coordinator.commanded_rails(UID_LIVING) is None
