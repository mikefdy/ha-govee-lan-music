from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import CONF_MODES, DOMAIN
from .device import GoveeMusicDevice
from .hub import PortInUse, get_hub

PLATFORMS = [Platform.LIGHT, Platform.SELECT, Platform.NUMBER]

type GoveeMusicConfigEntry = ConfigEntry[GoveeMusicDevice]


async def async_setup_entry(hass: HomeAssistant, entry: GoveeMusicConfigEntry) -> bool:
    hub = get_hub(hass)
    host = entry.data[CONF_HOST]
    try:
        await hub.acquire()
    except PortInUse as err:
        raise ConfigEntryNotReady(translation_domain=DOMAIN, translation_key="port_in_use") from err
    if not (lamp := await hub.find(host)):
        hub.forget(host)
        hub.release()
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN, translation_key="no_response", translation_placeholders={"host": host}
        )
    entry.runtime_data = GoveeMusicDevice(lamp, entry.options[CONF_MODES])
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: GoveeMusicConfigEntry) -> bool:
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    hub = get_hub(hass)
    hub.forget(entry.data[CONF_HOST])
    hub.release()
    return True
