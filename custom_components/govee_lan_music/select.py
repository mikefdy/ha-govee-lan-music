from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import GoveeMusicConfigEntry
from .const import OFF
from .entity import GoveeMusicEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GoveeMusicConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([MusicModeSelect(entry)])


class MusicModeSelect(GoveeMusicEntity, SelectEntity, RestoreEntity):
    def __init__(self, entry):
        super().__init__(entry, "music_mode")
        self._attr_options = [OFF, *self._device.modes]

    @property
    def current_option(self):
        return self._device.mode

    async def async_added_to_hass(self):
        if (state := await self.async_get_last_state()) and state.state in self.options:
            self._device.mode = state.state

    async def async_select_option(self, option):
        self._device.mode = option
        await self._device.async_apply()
        self.async_write_ha_state()
