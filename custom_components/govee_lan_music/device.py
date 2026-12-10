from dataclasses import dataclass, field

from govee_local_api import GoveeDevice

from . import protocol
from .const import DEFAULT_SENSITIVITY, NONE_EFFECT, OFF, OFF_KELVIN


@dataclass
class GoveeMusicDevice:
    lamp: GoveeDevice
    modes: dict[str, list[str]]
    mode: str = OFF
    sensitivity: int = DEFAULT_SENSITIVITY
    effect: str | None = None
    saved: tuple | None = None
    listeners: list = field(default_factory=list)

    async def async_select(self, mode):
        if mode == OFF:
            await self.async_restore()
        else:
            self.save()
            self.set(mode)
            await self.async_play()

    async def async_play(self):
        await protocol.play(self.lamp, self.modes[self.mode], self.sensitivity)

    async def async_effect(self, effect):
        if effect == NONE_EFFECT:
            if self.saved:
                await self.async_restore()
            return
        self.save()
        self.set(effect=effect)
        await self.lamp.set_scene(effect)

    async def async_restore(self):
        kelvin, rgb, brightness = self.saved or (OFF_KELVIN, (0, 0, 0), 0)
        self.set()
        if not kelvin and any(rgb):
            await self.lamp.set_rgb_color(*rgb)
        else:
            await self.lamp.set_temperature(kelvin or OFF_KELVIN)
        if brightness:
            await self.lamp.set_brightness(brightness)

    def save(self):
        if self.saved is None:
            self.saved = (self.lamp.temperature_color, self.lamp.rgb_color, self.lamp.brightness)

    def set(self, mode=OFF, effect=None):
        self.mode = mode
        self.effect = effect
        if mode == OFF and effect is None:
            self.saved = None
        for listener in self.listeners:
            listener()
