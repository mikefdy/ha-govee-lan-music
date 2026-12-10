from unittest.mock import patch

import pytest


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def sent():
    messages = []

    async def send(host, cmd, data):
        messages.append((host, cmd, data))

    with (
        patch("custom_components.govee_lan_music.protocol.send", send),
        patch("custom_components.govee_lan_music.protocol.TURN_ON_DELAY", 0),
        patch("custom_components.govee_lan_music.protocol.BLINK_DELAY", 0),
    ):
        yield messages
