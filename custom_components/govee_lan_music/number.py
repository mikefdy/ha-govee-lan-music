from homeassistant.components.number import NumberMode, RestoreNumber
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import GoveeMusicConfigEntry
from .const import OFF
from .entity import GoveeMusicEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GoveeMusicConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([MusicSensitivityNumber(entry)])


class MusicSensitivityNumber(GoveeMusicEntity, RestoreNumber):
    _attr_native_min_value = 0
    _attr_native_max_value = 99
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER

    def __init__(self, entry):
        super().__init__(entry, "music_sensitivity")

    @property
    def native_value(self):
        return self._device.sensitivity

    async def async_added_to_hass(self):
        if (data := await self.async_get_last_number_data()) and data.native_value is not None:
            self._device.sensitivity = int(data.native_value)

    async def async_set_native_value(self, value):
        self._device.sensitivity = int(value)
        if self._device.mode != OFF:
            await self._device.async_apply()
        self.async_write_ha_state()
