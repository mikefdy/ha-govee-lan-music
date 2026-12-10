from errno import EADDRINUSE
from unittest.mock import patch

from govee_local_api import GoveeController

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.govee_lan_music.const import DOMAIN
from custom_components.govee_lan_music.presets import PRESETS
from custom_components.govee_lan_music.protocol import message

HOST = "10.0.0.40"


def cmds(*payloads):
    return message(payloads, 0).data["command"]


async def setup_entry(hass, model="H6022", modes=None, host=HOST, title="Table Lamp"):
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=title,
        data={"host": host, "model": model},
        options={"modes": PRESETS[model]["modes"] if modes is None else modes},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_user_flow_blinks_and_creates_preset_entry(hass, sent):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Floor Lamp", "host": HOST, "model": "H6076"}
    )
    assert result["type"] is FlowResultType.MENU
    assert sent == [(HOST, "turn", {"value": 0}), (HOST, "turn", {"value": 1})]

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "blink"})
    assert result["type"] is FlowResultType.MENU
    assert len(sent) == 4

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "create"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"host": HOST, "model": "H6076"}
    assert list(result["options"]["modes"]) == list(PRESETS["H6076"]["modes"])

    states = hass.states.get("select.floor_lamp_music_mode")
    assert states.attributes["options"][0] == "Off"


async def test_user_flow_custom_model_has_no_modes(hass, sent):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Strip", "host": HOST, "model": "H619A"}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "create"})
    assert result["options"] == {"modes": {}}


async def test_user_flow_errors(hass, sent):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Lamp", "host": "10.0.0.99", "model": "H6076"}
    )
    assert result["errors"] == {"base": "no_response"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Lamp", "host": HOST, "model": "H6076"}
    )
    assert result["type"] is FlowResultType.MENU
    hass.config_entries.flow.async_abort(result["flow_id"])
    assert hass.data[DOMAIN].controller is None


async def test_user_flow_port_in_use(hass, sent):
    async def busy(self, **kwargs):
        raise OSError(EADDRINUSE, "in use")

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    with patch.object(GoveeController, "start", busy):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"name": "Lamp", "host": HOST, "model": "H6076"}
        )
    assert result["errors"] == {"base": "port_in_use"}


async def test_user_flow_with_govee_light_local_loaded(hass, sent):
    MockConfigEntry(domain="govee_light_local", state=ConfigEntryState.LOADED).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Lamp", "host": HOST, "model": "H6076"}
    )
    assert result["errors"] == {"base": "port_in_use"}
    assert sent.starts == []


async def test_select_and_sensitivity_send_frames(hass, sent):
    await setup_entry(hass)

    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.table_lamp_music_mode", "option": "Ambient · Lava lamp"}, blocking=True
    )
    assert sent[0] == (HOST, "turn", {"value": 1})
    assert sent[1] == (HOST, "ptReal", {"command": cmds("33 05 01 00", "33 05 13 06 63")})

    await hass.services.async_call(
        "number", "set_value", {"entity_id": "number.table_lamp_music_sensitivity", "value": 10}, blocking=True
    )
    assert sent[3] == (HOST, "ptReal", {"command": cmds("33 05 01 00", "33 05 13 06 0a")})

    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.table_lamp_music_mode", "option": "Off"}, blocking=True
    )
    assert sent[4] == (HOST, "colorwc", {"color": {"r": 0, "g": 0, "b": 0}, "colorTemInKelvin": 2000})

    sent.clear()
    await hass.services.async_call(
        "number", "set_value", {"entity_id": "number.table_lamp_music_sensitivity", "value": 50}, blocking=True
    )
    assert sent == []


async def test_options_test_code_and_save(hass, sent):
    entry = await setup_entry(hass, modes={})

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU

    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "test"})
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"frames": "zz", "value": "00", "sensitivity": 99}
    )
    assert result["errors"] == {"frames": "invalid_frames"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"frames": "33 05 01 00\n33 05 13 02 {s}", "value": "00", "sensitivity": 99}
    )
    assert result["step_id"] == "test_result"
    assert sent[-1][1] == "ptReal"

    result = await hass.config_entries.options.async_configure(result["flow_id"], {"name": "Off", "next": "save"})
    assert result["errors"] == {"name": "name_taken"}

    result = await hass.config_entries.options.async_configure(result["flow_id"], {"name": "Red", "next": "save"})
    assert result["type"] is FlowResultType.MENU

    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "save"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    assert entry.options["modes"] == {"Red": ["33 05 01 00", "33 05 13 02 {s}"]}
    assert hass.states.get("select.table_lamp_music_mode").attributes["options"] == ["Off", "Red"]


async def test_options_test_steps_through_values(hass, sent):
    entry = await setup_entry(hass, modes={})

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "test"})
    suggested = {k.schema: k.description["suggested_value"] for k in result["data_schema"].schema}
    assert suggested["frames"] == "33 05 01 00\n33 05 13 {m} {s}"
    assert suggested["value"] == "00"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"frames": suggested["frames"], "value": "03", "sensitivity": 99}
    )
    assert sent[-1] == (HOST, "ptReal", {"command": cmds("33 05 01 00", "33 05 13 03 63")})

    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next": "edit"})
    suggested = {k.schema: k.description["suggested_value"] for k in result["data_schema"].schema}
    assert suggested["value"] == "04"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"frames": suggested["frames"], "value": "04", "sensitivity": 99}
    )
    assert sent[-1] == (HOST, "ptReal", {"command": cmds("33 05 01 00", "33 05 13 04 63")})

    result = await hass.config_entries.options.async_configure(result["flow_id"], {"name": "Glow", "next": "save"})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "save"})
    await hass.async_block_till_done()
    assert entry.options["modes"] == {"Glow": ["33 05 01 00", "33 05 13 04 {s}"]}


async def test_options_sweep_names_values(hass, sent):
    entry = await setup_entry(hass, modes={})

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "sweep"})
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"frames": "33 05 13 02 {s}", "start": "01", "end": "03", "sensitivity": 99}
    )
    assert result["errors"] == {"frames": "invalid_sweep"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"frames": "33 05 01 00\n33 05 13 {m} {s}", "start": "02", "end": "03", "sensitivity": 99},
    )
    assert result["step_id"] == "sweep_step"
    assert sent[-1][2]["command"][1] == cmds("33 05 13 02 63")[0]

    result = await hass.config_entries.options.async_configure(result["flow_id"], {"name": "Flash", "next": "next"})
    assert sent[-1][2]["command"][1] == cmds("33 05 13 03 63")[0]

    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next": "next"})
    assert result["type"] is FlowResultType.MENU

    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "remove"})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"modes": []})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "save"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["modes"] == {"Flash": ["33 05 01 00", "33 05 13 02 {s}"]}


async def test_reconfigure_changes_host(hass, sent):
    entry = await setup_entry(hass)
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"host": "10.0.0.41"})
    assert result["reason"] == "reconfigure_successful"
    assert entry.data["host"] == "10.0.0.41"
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.lamp.ip == "10.0.0.41"
    assert hass.data[DOMAIN].controller.get_device_by_ip(HOST) is None
