import asyncio

from govee_local_api.message import PtRealMessage

from .const import BLINK_DELAY, FRAME_SIZE, TURN_ON_DELAY


def render(payload, sensitivity, value=None):
    text = payload.replace("{s}", f"{max(0, min(int(sensitivity), 99)):02x}")
    if value is not None:
        text = text.replace("{m}", f"{value:02x}")
    return text


def frame(payload, sensitivity, value=None):
    data = bytes.fromhex(render(payload, sensitivity, value))
    if len(data) > FRAME_SIZE:
        raise ValueError(f"{payload} is longer than {FRAME_SIZE} bytes")
    return data.ljust(FRAME_SIZE, b"\0")


def message(payloads, sensitivity, value=None):
    return PtRealMessage([frame(p, sensitivity, value) for p in payloads])


async def blink(lamp):
    await lamp.turn_off()
    await asyncio.sleep(BLINK_DELAY)
    await lamp.turn_on()


async def play(lamp, payloads, sensitivity, value=None):
    msg = message(payloads, sensitivity, value)
    await lamp.turn_on()
    await asyncio.sleep(TURN_ON_DELAY)
    lamp.controller._send_message(msg, lamp)
