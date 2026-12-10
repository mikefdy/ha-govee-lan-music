from datetime import timedelta
from pathlib import Path
import shutil

from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from .test_flows import setup_entry

BLUEPRINT = Path(__file__).parents[1] / "blueprints/automation/govee_lan_music/music_when_loud.yaml"
LAMP = "select.table_lamp_music_mode"


async def test_music_when_loud(hass, sent):
    target = Path(hass.config.path("blueprints/automation/govee_lan_music"))
    target.mkdir(parents=True, exist_ok=True)
    shutil.copy(BLUEPRINT, target)
    await setup_entry(hass)
    hass.states.async_set("media_player.living_room", "paused", {"volume_level": 0.6})

    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "use_blueprint": {
                    "path": "govee_lan_music/music_when_loud.yaml",
                    "input": {
                        "player": "media_player.living_room",
                        "volume": 50,
                        "lamp": LAMP,
                        "mode": "Ambient · Lava lamp",
                        "off_when_stopped": True,
                    },
                }
            }
        },
    )
    await hass.async_block_till_done()

    hass.states.async_set("media_player.living_room", "playing", {"volume_level": 0.4})
    await hass.async_block_till_done()
    assert hass.states.get(LAMP).state == "Off"

    hass.states.async_set("media_player.living_room", "playing", {"volume_level": 0.6})
    await hass.async_block_till_done()
    assert hass.states.get(LAMP).state == "Ambient · Lava lamp"

    hass.states.async_set("media_player.living_room", "paused", {"volume_level": 0.6})
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=2))
    await hass.async_block_till_done()
    assert hass.states.get(LAMP).state == "Off"
    assert sent[-1][1] == "colorwc"
