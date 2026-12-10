import json
from unittest.mock import MagicMock, patch

from govee_local_api import GoveeController
import pytest

from custom_components.govee_lan_music.const import DOMAIN

LAMPS = {"10.0.0.40": "H6022", "10.0.0.41": "H6076"}
TRANSPORTS = {}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


class Sent(list):
    starts: list


class Transport:
    def __init__(self, protocol, sent):
        self.protocol = protocol
        self.controller = protocol.controller
        self.sent = sent
        self.closed = False

    def get_extra_info(self, name):
        return MagicMock()

    def is_closing(self):
        return self.closed

    def close(self):
        self.closed = True
        self.controller._loop.call_soon(self.protocol.connection_lost, None)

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
    await TRANSPORTS[hass.data[DOMAIN].controller].receive(host, "devStatus", data)
    await hass.async_block_till_done()


@pytest.fixture
def sent(hass):
    messages = Sent()
    messages.starts = []
    real_start = GoveeController.start

    async def start(self, **kwargs):
        messages.starts.append(self)
        await real_start(self, **kwargs)

    async def endpoint(factory, **kwargs):
        protocol = factory()
        transport = TRANSPORTS[protocol.controller] = Transport(protocol, messages)
        protocol.connection_made(transport)
        return transport, protocol

    with (
        patch.object(GoveeController, "start", start),
        patch.object(GoveeController, "_create_listening_socket", MagicMock()),
        patch.object(hass.loop, "create_datagram_endpoint", endpoint),
        patch("custom_components.govee_lan_music.protocol.TURN_ON_DELAY", 0),
        patch("custom_components.govee_lan_music.protocol.BLINK_DELAY", 0),
        patch("custom_components.govee_lan_music.hub.POLL_INTERVAL", 0.01),
        patch("custom_components.govee_lan_music.hub.DISCOVERY_TIMEOUT", 0.1),
    ):
        yield messages
        for controller in messages.starts:
            controller.cleanup()
    TRANSPORTS.clear()
