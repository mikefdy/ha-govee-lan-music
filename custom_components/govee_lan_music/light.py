from govee_local_api import GoveeLightFeatures
from govee_local_api.message import ColorMessage

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_EFFECT,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
    LightEntityFeature,
    filter_supported_color_modes,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import GoveeMusicConfigEntry
from .const import DEVICE_TIMEOUT, NONE_EFFECT
from .entity import GoveeMusicEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GoveeMusicConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([GoveeLight(entry)])


class GoveeLight(GoveeMusicEntity, LightEntity):
    _attr_assumed_state = False
    _attr_name = None
    _attr_min_color_temp_kelvin = ColorMessage.TEMPERATURE_MIN_KELVIN
    _attr_max_color_temp_kelvin = ColorMessage.TEMPERATURE_MAX_KELVIN

    def __init__(self, entry):
        super().__init__(entry, "light")
        self._lamp = self._device.lamp
        caps = self._lamp.capabilities
        modes = {ColorMode.ONOFF}
        if GoveeLightFeatures.COLOR_RGB & caps.features:
            modes.add(ColorMode.RGB)
        if GoveeLightFeatures.COLOR_KELVIN_TEMPERATURE & caps.features:
            modes.add(ColorMode.COLOR_TEMP)
        if GoveeLightFeatures.BRIGHTNESS & caps.features:
            modes.add(ColorMode.BRIGHTNESS)
        if GoveeLightFeatures.SCENES & caps.features and caps.scenes:
            self._attr_supported_features = LightEntityFeature.EFFECT
            self._attr_effect_list = [NONE_EFFECT, *caps.scenes]
        self._attr_supported_color_modes = filter_supported_color_modes(modes)

    @property
    def available(self):
        return dt_util.utcnow() - self._lamp.lastseen < DEVICE_TIMEOUT

    @property
    def is_on(self):
        return self._lamp.on

    @property
    def brightness(self):
        return int(self._lamp.brightness / 100 * 255)

    @property
    def color_temp_kelvin(self):
        return self._lamp.temperature_color

    @property
    def rgb_color(self):
        return self._lamp.rgb_color

    @property
    def effect(self):
        return self._device.effect

    @property
    def color_mode(self):
        if len(self._attr_supported_color_modes) == 1:
            return next(iter(self._attr_supported_color_modes))
        if self._lamp.temperature_color:
            return ColorMode.COLOR_TEMP
        return ColorMode.RGB

    async def async_turn_on(self, **kwargs):
        if ATTR_BRIGHTNESS in kwargs:
            await self._lamp.set_brightness(int(kwargs[ATTR_BRIGHTNESS] / 255 * 100))
        if ATTR_RGB_COLOR in kwargs:
            self._device.set()
            await self._lamp.set_rgb_color(*kwargs[ATTR_RGB_COLOR])
        elif ATTR_COLOR_TEMP_KELVIN in kwargs:
            self._device.set()
            await self._lamp.set_temperature(int(kwargs[ATTR_COLOR_TEMP_KELVIN]))
        elif kwargs.get(ATTR_EFFECT) in (self.effect_list or ()):
            await self._device.async_effect(kwargs[ATTR_EFFECT])
        if not self.is_on or not kwargs:
            await self._lamp.turn_on()
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs):
        await self._lamp.turn_off()
        self.async_write_ha_state()

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self._lamp.set_update_callback(self._update)
        self.async_on_remove(lambda: self._lamp.set_update_callback(None))

    @callback
    def _update(self, lamp):
        self.async_write_ha_state()
