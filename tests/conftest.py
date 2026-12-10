import json
from types import SimpleNamespace
from unittest.mock import patch

from govee_local_api import GoveeController
import pytest

from custom_components.govee_lan_music.const import DOMAIN

LAMPS = {"10.0.0.40": "H6022", "10.0.0.41": "H6076"}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


class Sent(list):
    starts: list


class Transport:
    def __init__(self, controller, sent):
        self.controller = controller
        self.sent = sent
        self.closed = False
        self.protocol = SimpleNamespace(transport=self, listening_address="0.0.0.0")

    def is_closing(self):
        return self.closed

    def close(self):
        self.closed = True
        self.controller._loop.call_soon(self.controller._protocol_disconnected, self.protocol)

    def sendto(self, data, addr):
        msg = json.loads(data)["msg"]
        host = addr[0]
        if msg["cmd"] == "scan":
            if host in LAMPS:
                reply = {"ip": host, "device": f"fp-{host}", "sku": LAMPS[host]}
                self.controller._loop.create_task(self.receive(host, "scan", reply))
        elif msg["cmd"] != "devStatus":
            self.sent.append((host, msg["cmd"], msg["data"]))

    async def receive(self, host, cmd, data):
        message = json.dumps({"msg": {"cmd": cmd, "data": data}}).encode()
        await self.controller._handle_datagram_received(message, (host, 4002), self.protocol)


async def push(hass, host, **data):
    await hass.data[DOMAIN].controller._transports[0].receive(host, "devStatus", data)
    await hass.async_block_till_done()


@pytest.fixture
def sent():
    messages = Sent()
    messages.starts = []

    async def start(self, *, require_all=True):
        self._closing = False
        self._transports = [Transport(self, messages)]
        self._protocols = [self._transports[0].protocol]
        self._listening_addresses = ["0.0.0.0"]
        self._networks = [None]
        messages.starts.append(self)

    with (
        patch.object(GoveeController, "start", start),
        patch("custom_components.govee_lan_music.protocol.TURN_ON_DELAY", 0),
        patch("custom_components.govee_lan_music.protocol.BLINK_DELAY", 0),
        patch("custom_components.govee_lan_music.hub.POLL_INTERVAL", 0.01),
        patch("custom_components.govee_lan_music.hub.DISCOVERY_TIMEOUT", 0.1),
    ):
        yield messages
