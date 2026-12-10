from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import CONF_MODEL, DOMAIN


class GoveeMusicEntity(Entity):
    _attr_has_entity_name = True
    _attr_assumed_state = True

    def __init__(self, entry, key):
        self._device = entry.runtime_data
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Govee",
            model=entry.data[CONF_MODEL],
        )

    async def async_added_to_hass(self):
        listeners = self._device.listeners
        listeners.append(self.async_write_ha_state)
        self.async_on_remove(lambda: listeners.remove(self.async_write_ha_state))
