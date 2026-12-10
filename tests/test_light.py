from errno import EADDRINUSE
from unittest.mock import patch

from govee_local_api import GoveeController

from homeassistant.components.light import ColorMode, LightEntityFeature
from homeassistant.config_entries import ConfigEntryState

from custom_components.govee_lan_music.const import DOMAIN

from .conftest import push
from .test_flows import HOST, cmds, setup_entry

LIGHT = "light.table_lamp"
MODE = "select.table_lamp_music_mode"


async def light(hass, service, **data):
    await hass.services.async_call("light", service, {"entity_id": LIGHT, **data}, blocking=True)


async def select(hass, option, entity_id=MODE):
    await hass.services.async_call(
        "select", "select_option", {"entity_id": entity_id, "option": option}, blocking=True
    )


async def test_light_capabilities(hass, sent):
    await setup_entry(hass)
    state = hass.states.get(LIGHT)
    assert state.state == "off"
    assert set(state.attributes["supported_color_modes"]) == {ColorMode.RGB, ColorMode.COLOR_TEMP}
    assert state.attributes["supported_features"] == LightEntityFeature.EFFECT
    assert state.attributes["min_color_temp_kelvin"] == 2000
    assert state.attributes["max_color_temp_kelvin"] == 9000
    assert state.attributes["effect_list"][:3] == ["none", "rainbow", "forest"]


async def test_light_commands(hass, sent):
    await setup_entry(hass)

    await light(hass, "turn_on")
    assert sent[-1] == (HOST, "turn", {"value": 1})
    assert hass.states.get(LIGHT).state == "on"

    sent.clear()
    await light(hass, "turn_on", brightness=255, rgb_color=[255, 0, 10])
    assert sent == [(HOST, "brightness", {"value": 100}), (HOST, "colorwc", {"color": {"r": 255, "g": 0, "b": 10}, "colorTemInKelvin": 0})]
    state = hass.states.get(LIGHT)
    assert state.attributes["color_mode"] == ColorMode.RGB
    assert state.attributes["rgb_color"] == (255, 0, 10)
    assert state.attributes["brightness"] == 255

    sent.clear()
    await light(hass, "turn_on", color_temp_kelvin=3000)
    assert sent == [(HOST, "colorwc", {"color": {"r": 0, "g": 0, "b": 0}, "colorTemInKelvin": 3000})]
    assert hass.states.get(LIGHT).attributes["color_mode"] == ColorMode.COLOR_TEMP

    sent.clear()
    await light(hass, "turn_on", effect="forest")
    assert sent == [(HOST, "ptReal", {"command": cmds("33 05 04 2c")})]
    assert hass.states.get(LIGHT).attributes["effect"] == "forest"

    sent.clear()
    await light(hass, "turn_on", effect="none")
    assert sent == [(HOST, "colorwc", {"color": {"r": 0, "g": 0, "b": 0}, "colorTemInKelvin": 3000}), (HOST, "brightness", {"value": 100})]
    assert hass.states.get(LIGHT).attributes["effect"] is None

    sent.clear()
    await light(hass, "turn_off")
    assert sent == [(HOST, "turn", {"value": 0})]
    assert hass.states.get(LIGHT).state == "off"


async def test_light_state_pushed_from_device(hass, sent):
    await setup_entry(hass)

    await push(hass, HOST, onOff=1, brightness=50, color={"r": 0, "g": 0, "b": 0}, colorTemInKelvin=4000)
    state = hass.states.get(LIGHT)
    assert state.state == "on"
    assert state.attributes["brightness"] == 127
    assert state.attributes["color_temp_kelvin"] == 4000

    await push(hass, HOST, onOff=1, brightness=100, color={"r": 0, "g": 255, "b": 0}, colorTemInKelvin=0)
    state = hass.states.get(LIGHT)
    assert state.attributes["color_mode"] == ColorMode.RGB
    assert state.attributes["rgb_color"] == (0, 255, 0)

    await push(hass, HOST, onOff=0)
    assert hass.states.get(LIGHT).state == "off"


async def test_off_restores_light(hass, sent):
    await setup_entry(hass)
    await push(hass, HOST, onOff=1, brightness=40, color={"r": 10, "g": 20, "b": 30}, colorTemInKelvin=0)

    await select(hass, "Ambient · Lava lamp")
    await select(hass, "Ambient · Glow")
    sent.clear()
    await select(hass, "Off")
    assert sent == [
        (HOST, "colorwc", {"color": {"r": 10, "g": 20, "b": 30}, "colorTemInKelvin": 0}),
        (HOST, "brightness", {"value": 40}),
    ]
    assert hass.states.get(MODE).state == "Off"

    sent.clear()
    await select(hass, "Off")
    assert sent == [(HOST, "colorwc", {"color": {"r": 0, "g": 0, "b": 0}, "colorTemInKelvin": 2000})]


async def test_light_colour_ends_music_mode(hass, sent):
    await setup_entry(hass)
    await select(hass, "Ambient · Lava lamp")
    await light(hass, "turn_on", color_temp_kelvin=2700)
    assert hass.states.get(MODE).state == "Off"

    await select(hass, "Ambient · Lava lamp")
    await light(hass, "turn_on", effect="ocean")
    assert hass.states.get(MODE).state == "Off"
    assert hass.states.get(LIGHT).attributes["effect"] == "ocean"

    sent.clear()
    await select(hass, "Off")
    assert sent[0] == (HOST, "colorwc", {"color": {"r": 0, "g": 0, "b": 0}, "colorTemInKelvin": 2700})
    assert hass.states.get(LIGHT).attributes["effect"] is None


async def test_controller_shared_across_entries(hass, sent):
    table = await setup_entry(hass)
    floor = await setup_entry(hass, model="H6076", host="10.0.0.41", title="Floor Lamp")
    assert len(sent.starts) == 1
    assert hass.states.get("light.floor_lamp").state == "off"
    assert table.runtime_data.lamp.controller is floor.runtime_data.lamp.controller

    await select(hass, "On beat · Flashing bright", "select.floor_lamp_music_mode")
    assert sent[-1][0] == "10.0.0.41"

    await hass.config_entries.async_unload(table.entry_id)
    assert hass.data[DOMAIN].controller is sent.starts[0]
    await hass.config_entries.async_unload(floor.entry_id)
    assert hass.data[DOMAIN].controller is None


async def test_setup_retries_when_port_in_use(hass, sent):
    async def busy(self, **kwargs):
        raise OSError(EADDRINUSE, "in use")

    with patch.object(GoveeController, "start", busy):
        entry = await setup_entry(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert "Remove Govee lights local" in entry.reason


async def test_setup_retries_when_lamp_silent(hass, sent):
    entry = await setup_entry(hass, host="10.0.0.99")
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert hass.data[DOMAIN].controller is None
