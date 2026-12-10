from datetime import timedelta

DOMAIN = "govee_lan_music"
CORE_DOMAIN = "govee_light_local"

CONF_MODEL = "model"
CONF_MODES = "modes"

FRAME_SIZE = 19
TURN_ON_DELAY = 0.5
BLINK_DELAY = 1
DISCOVERY_TIMEOUT = 5
POLL_INTERVAL = 1
UPDATE_INTERVAL = 30
DEVICE_TIMEOUT = timedelta(seconds=UPDATE_INTERVAL * 3)

OFF = "Off"
OFF_KELVIN = 2000
NONE_EFFECT = "none"
DEFAULT_SENSITIVITY = 99
