import asyncio
import base64
import json

from .const import BLINK_DELAY, COMMAND_PORT, FRAME_SIZE, TURN_ON_DELAY


def render(payload, sensitivity, value=None):
    text = payload.replace("{s}", f"{max(0, min(int(sensitivity), 99)):02x}")
    if value is not None:
        text = text.replace("{m}", f"{value:02x}")
    return text


def frame(payload, sensitivity, value=None):
    data = bytes.fromhex(render(payload, sensitivity, value))
    if len(data) > FRAME_SIZE:
        raise ValueError(f"{payload} is longer than {FRAME_SIZE} bytes")
    data = data.ljust(FRAME_SIZE, b"\0")
    checksum = 0
    for byte in data:
        checksum ^= byte
    return base64.b64encode(data + bytes([checksum])).decode()


async def send(host, cmd, data):
    loop = asyncio.get_running_loop()
    transport, _ = await loop.create_datagram_endpoint(
        asyncio.DatagramProtocol, remote_addr=(host, COMMAND_PORT)
    )
    try:
        transport.sendto(json.dumps({"msg": {"cmd": cmd, "data": data}}).encode())
    finally:
        transport.close()


async def turn(host, on):
    await send(host, "turn", {"value": int(on)})


async def blink(host):
    await turn(host, False)
    await asyncio.sleep(BLINK_DELAY)
    await turn(host, True)


async def warm_white(host, kelvin):
    await send(host, "colorwc", {"color": {"r": 0, "g": 0, "b": 0}, "colorTemInKelvin": kelvin})


async def play(host, payloads, sensitivity, value=None):
    commands = [frame(p, sensitivity, value) for p in payloads]
    await turn(host, True)
    await asyncio.sleep(TURN_ON_DELAY)
    await send(host, "ptReal", {"command": commands})
