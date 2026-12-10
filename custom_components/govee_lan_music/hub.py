import asyncio
from errno import EADDRINUSE
import logging

from govee_local_api import GoveeController

from homeassistant.core import HomeAssistant, callback

from .const import CORE_DOMAIN, DISCOVERY_TIMEOUT, DOMAIN, POLL_INTERVAL, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)


class PortInUse(Exception):
    pass


class Hub:
    def __init__(self, hass):
        self.hass = hass
        self.lock = asyncio.Lock()
        self.controller = None
        self.users = 0

    async def acquire(self):
        async with self.lock:
            if not self.users:
                if self.hass.config_entries.async_loaded_entries(CORE_DOMAIN):
                    raise PortInUse
                controller = GoveeController(
                    loop=self.hass.loop, logger=_LOGGER, update_interval=UPDATE_INTERVAL
                )
                try:
                    await controller.start()
                except OSError as err:
                    if err.errno == EADDRINUSE:
                        raise PortInUse from err
                    raise
                self.controller = controller
            self.users += 1

    async def find(self, host):
        controller = self.controller
        controller.add_device_to_discovery_queue(host)
        try:
            async with asyncio.timeout(DISCOVERY_TIMEOUT):
                while not (lamp := controller.get_device_by_ip(host)):
                    controller.send_discovery_message()
                    await asyncio.sleep(POLL_INTERVAL)
        except TimeoutError:
            return None
        controller.send_update_message()
        return lamp

    @callback
    def forget(self, host):
        self.controller.remove_device_from_discovery_queue(host)
        if lamp := self.controller.get_device_by_ip(host):
            self.controller.remove_device(lamp)

    @callback
    def release(self):
        self.users -= 1
        if not self.users:
            self.controller.cleanup()
            self.controller = None


@callback
def get_hub(hass: HomeAssistant) -> Hub:
    if DOMAIN not in hass.data:
        hass.data[DOMAIN] = Hub(hass)
    return hass.data[DOMAIN]
