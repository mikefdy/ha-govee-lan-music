import probatio

from homeassistant.config_entries import ConfigEntryState, ConfigFlow, OptionsFlowWithReload
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
)

from . import protocol
from .const import CONF_MODEL, CONF_MODES, DEFAULT_SENSITIVITY, DOMAIN, OFF
from .hub import PortInUse, get_hub
from .presets import DEFAULT_SWEEP, PRESETS

CONF_FRAMES = "frames"
CONF_SENSITIVITY = "sensitivity"
CONF_START = "start"
CONF_END = "end"
CONF_VALUE = "value"
CONF_NEXT = "next"

USER_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_NAME): str,
        probatio.Required(CONF_HOST): str,
        probatio.Required(CONF_MODEL): SelectSelector(
            SelectSelectorConfig(
                options=[SelectOptionDict(value=k, label=p["label"]) for k, p in PRESETS.items()],
                custom_value=True,
                mode=SelectSelectorMode.DROPDOWN,
            )
        ),
    }
)

FRAMES = TextSelector(TextSelectorConfig(multiline=True))
SENSITIVITY = NumberSelector(
    NumberSelectorConfig(min=0, max=99, step=1, mode=NumberSelectorMode.SLIDER)
)
VALUE = SelectSelector(
    SelectSelectorConfig(options=[f"{v:02x}" for v in range(0x100)], mode=SelectSelectorMode.DROPDOWN)
)


def next_selector(options):
    return SelectSelector(
        SelectSelectorConfig(options=options, translation_key=CONF_NEXT, mode=SelectSelectorMode.LIST)
    )


def parse_frames(text, sweep=False):
    frames = [line.strip() for line in text.splitlines() if line.strip()]
    if not frames:
        raise ValueError("no frames")
    if sweep and not any("{m}" in f for f in frames):
        raise ValueError("{m} placeholder")
    for f in frames:
        protocol.frame(f, 0, 0)
    return frames


def code_list(frames):
    return "\n".join(f"`{f}`" for f in frames)


class GoveeLanMusicConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self._input = {}
        self._hub = None
        self._lamp = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return GoveeLanMusicOptionsFlow()

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            self._async_abort_entries_match({CONF_HOST: user_input[CONF_HOST]})
            self._input = user_input
            try:
                await self._find(user_input[CONF_HOST])
            except PortInUse:
                errors["base"] = "port_in_use"
            else:
                if self._lamp:
                    await protocol.blink(self._lamp)
                    return self._blink_menu()
                errors["base"] = "no_response"
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, self._input),
            errors=errors,
        )

    async def async_step_blink(self, user_input=None):
        await protocol.blink(self._lamp)
        return self._blink_menu()

    async def async_step_create(self, user_input=None):
        model = self._input[CONF_MODEL]
        self._lamp = None
        return self.async_create_entry(
            title=self._input[CONF_NAME],
            data={CONF_HOST: self._input[CONF_HOST], CONF_MODEL: model},
            options={CONF_MODES: dict(PRESETS.get(model, {}).get("modes", {}))},
        )

    async def async_step_reconfigure(self, user_input=None):
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            return self.async_update_reload_and_abort(entry, data_updates=user_input)
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema({probatio.Required(CONF_HOST): str}), entry.data
            ),
        )

    async def _find(self, host):
        if self._hub is None:
            hub = get_hub(self.hass)
            await hub.acquire()
            self._hub = hub
        if self._lamp:
            self._hub.forget(self._lamp.ip)
        self._lamp = await self._hub.find(host)
        if not self._lamp:
            self._hub.forget(host)

    @callback
    def async_remove(self):
        if self._hub:
            if self._lamp:
                self._hub.forget(self._lamp.ip)
            self._hub.release()

    def _blink_menu(self):
        return self.async_show_menu(
            step_id="blink",
            menu_options=["create", "blink", "user"],
            description_placeholders={"host": self._input[CONF_HOST]},
        )


class GoveeLanMusicOptionsFlow(OptionsFlowWithReload):
    def __init__(self):
        self._modes = None
        self._frames = []
        self._sensitivity = DEFAULT_SENSITIVITY
        self._value = 0
        self._end = 0

    @property
    def _lamp(self):
        return self.config_entry.runtime_data.lamp

    async def async_step_init(self, user_input=None):
        if self.config_entry.state is not ConfigEntryState.LOADED:
            return self.async_abort(reason="not_loaded")
        if self._modes is None:
            self._modes = dict(self.config_entry.options[CONF_MODES])
        return self.async_show_menu(
            step_id="init",
            menu_options=["test", "sweep", "remove", "save"],
            description_placeholders={
                "count": str(len(self._modes)),
                "modes": ", ".join(self._modes) or "none yet",
            },
        )

    async def async_step_save(self, user_input=None):
        return self.async_create_entry(data={CONF_MODES: self._modes})

    async def async_step_test(self, user_input=None):
        errors = {}
        if user_input is not None:
            self._sensitivity = int(user_input[CONF_SENSITIVITY])
            self._value = int(user_input[CONF_VALUE], 16)
            try:
                self._frames = parse_frames(user_input[CONF_FRAMES])
                await protocol.play(self._lamp, self._frames, self._sensitivity, self._value)
            except ValueError:
                errors[CONF_FRAMES] = "invalid_frames"
            else:
                return await self.async_step_test_result()
        schema = probatio.Schema(
            {
                probatio.Required(CONF_FRAMES): FRAMES,
                probatio.Required(CONF_VALUE): VALUE,
                probatio.Required(CONF_SENSITIVITY): SENSITIVITY,
            }
        )
        return self.async_show_form(
            step_id="test",
            data_schema=self.add_suggested_values_to_schema(
                schema,
                user_input
                or {
                    CONF_FRAMES: "\n".join(self._frames or self._sweep_default()),
                    CONF_VALUE: f"{self._value:02x}",
                    CONF_SENSITIVITY: self._sensitivity,
                },
            ),
            errors=errors,
        )

    async def async_step_test_result(self, user_input=None):
        errors = {}
        if user_input is not None:
            name = user_input.get(CONF_NAME, "").strip()
            if user_input[CONF_NEXT] == "edit":
                if any("{m}" in f for f in self._frames):
                    self._value = min(self._value + 1, 0xFF)
                return await self.async_step_test()
            if user_input[CONF_NEXT] == "menu":
                return await self.async_step_init()
            if error := self._name_error(name):
                errors[CONF_NAME] = error
            else:
                self._modes[name] = self._rendered()
                return await self.async_step_init()
        return self.async_show_form(
            step_id="test_result",
            data_schema=probatio.Schema(
                {
                    probatio.Optional(CONF_NAME): str,
                    probatio.Required(CONF_NEXT, default="save"): next_selector(["save", "edit", "menu"]),
                }
            ),
            description_placeholders={
                "frames": code_list([protocol.render(f, self._sensitivity, self._value) for f in self._frames])
            },
            errors=errors,
        )

    async def async_step_sweep(self, user_input=None):
        errors = {}
        if user_input is not None:
            self._sensitivity = int(user_input[CONF_SENSITIVITY])
            try:
                self._frames = parse_frames(user_input[CONF_FRAMES], sweep=True)
            except ValueError:
                errors[CONF_FRAMES] = "invalid_sweep"
            try:
                self._value = int(user_input[CONF_START], 16)
                self._end = int(user_input[CONF_END], 16)
                if not 0 <= self._value <= self._end <= 0xFF:
                    raise ValueError
            except ValueError:
                errors[CONF_END] = "invalid_range"
            if not errors:
                return await self.async_step_sweep_step()
        schema = probatio.Schema(
            {
                probatio.Required(CONF_FRAMES): FRAMES,
                probatio.Required(CONF_START): str,
                probatio.Required(CONF_END): str,
                probatio.Required(CONF_SENSITIVITY): SENSITIVITY,
            }
        )
        return self.async_show_form(
            step_id="sweep",
            data_schema=self.add_suggested_values_to_schema(
                schema,
                user_input
                or {
                    CONF_FRAMES: "\n".join(self._sweep_default()),
                    CONF_START: "00",
                    CONF_END: "10",
                    CONF_SENSITIVITY: self._sensitivity,
                },
            ),
            errors=errors,
        )

    async def async_step_sweep_step(self, user_input=None):
        errors = {}
        if user_input is not None:
            name = user_input.get(CONF_NAME, "").strip()
            if name and (error := self._name_error(name)):
                errors[CONF_NAME] = error
            else:
                if name:
                    self._modes[name] = self._rendered()
                if user_input[CONF_NEXT] == "stop":
                    return await self.async_step_init()
                if user_input[CONF_NEXT] == "next":
                    self._value += 1
                if self._value > self._end:
                    return await self.async_step_init()
        if not errors:
            await protocol.play(self._lamp, self._frames, self._sensitivity, self._value)
        return self.async_show_form(
            step_id="sweep_step",
            data_schema=probatio.Schema(
                {
                    probatio.Optional(CONF_NAME): str,
                    probatio.Required(CONF_NEXT, default="next"): next_selector(["next", "repeat", "stop"]),
                }
            ),
            description_placeholders={
                "value": f"{self._value:02x}",
                "end": f"{self._end:02x}",
                "frames": code_list(
                    [protocol.render(f, self._sensitivity, self._value) for f in self._frames]
                ),
            },
            errors=errors,
        )

    async def async_step_remove(self, user_input=None):
        if user_input is not None:
            for name in user_input[CONF_MODES]:
                self._modes.pop(name, None)
            return await self.async_step_init()
        return self.async_show_form(
            step_id="remove",
            data_schema=probatio.Schema(
                {
                    probatio.Optional(CONF_MODES, default=[]): SelectSelector(
                        SelectSelectorConfig(options=list(self._modes), multiple=True)
                    )
                }
            ),
            description_placeholders={
                "modes": "\n".join(f"- **{n}**: {', '.join(f'`{f}`' for f in fr)}" for n, fr in self._modes.items())
                or "No modes yet."
            },
        )

    def _rendered(self):
        return [f.replace("{m}", f"{self._value:02x}") for f in self._frames]

    def _sweep_default(self):
        return PRESETS.get(self.config_entry.data[CONF_MODEL], {}).get("sweep", DEFAULT_SWEEP)

    def _name_error(self, name):
        if not name:
            return "name_required"
        if name == OFF or name in self._modes:
            return "name_taken"
        return None
