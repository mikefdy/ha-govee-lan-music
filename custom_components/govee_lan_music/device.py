from dataclasses import dataclass

from . import protocol
from .const import DEFAULT_SENSITIVITY, OFF, OFF_KELVIN


@dataclass
class GoveeMusicDevice:
    host: str
    modes: dict[str, list[str]]
    mode: str = OFF
    sensitivity: int = DEFAULT_SENSITIVITY

    async def async_apply(self):
        if self.mode == OFF:
            await protocol.warm_white(self.host, OFF_KELVIN)
        else:
            await protocol.play(self.host, self.modes[self.mode], self.sensitivity)
