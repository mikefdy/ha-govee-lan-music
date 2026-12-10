import json
from pathlib import Path

from govee_local_api.light_capabilities import GOVEE_LIGHT_CAPABILITIES, SCENE_CODES

from custom_components.govee_lan_music.const import NONE_EFFECT

STRINGS = Path(__file__).parents[1] / "custom_components/govee_lan_music/translations/en.json"

names = set(SCENE_CODES).union(*(caps.scenes for caps in GOVEE_LIGHT_CAPABILITIES.values()))
strings = json.loads(STRINGS.read_text())
strings["entity"]["light"]["light"]["state_attributes"]["effect"]["state"] = {
    name: name.replace("_", " ").capitalize() for name in [NONE_EFFECT, *sorted(names - {NONE_EFFECT})]
}
STRINGS.write_text(json.dumps(strings, indent=2, ensure_ascii=False) + "\n")
