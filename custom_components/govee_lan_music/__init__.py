from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant

from .const import CONF_MODES
from .device import GoveeMusicDevice

PLATFORMS = [Platform.SELECT, Platform.NUMBER]

type GoveeMusicConfigEntry = ConfigEntry[GoveeMusicDevice]


async def async_setup_entry(hass: HomeAssistant, entry: GoveeMusicConfigEntry) -> bool:
    entry.runtime_data = GoveeMusicDevice(entry.data[CONF_HOST], entry.options[CONF_MODES])
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: GoveeMusicConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
