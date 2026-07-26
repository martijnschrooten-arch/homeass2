"""Config flow: instellen via de Home Assistant-interface, geen YAML nodig."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigFlow,
    ConfigEntry,
    OptionsFlow,
)
from homeassistant.core import callback
import homeassistant.helpers.config_validation as cv

from .const import (
    DOMAIN,
    CONF_GRID_POWER,
    CONF_GRID_INVERTED,
    CONF_PRICE_SENSOR,
    CONF_PRICE_ATTRIBUTE,
    CONF_MAX_GRID_POWER,
    CONF_UPDATE_INTERVAL,
    CONF_DEVICES,
    CONF_DEV_NAME,
    CONF_DEV_SWITCH,
    CONF_DEV_START_METHOD,
    CONF_DEV_SELECT_ENTITY,
    CONF_DEV_SELECT_OPTION,
    CONF_DEV_RUN_SENSOR,
    CONF_DEV_RUN_SENSOR_STATES,
    CONF_DEV_POWER,
    CONF_DEV_PRIORITY,
    CONF_DEV_DEADLINE,
    CONF_DEV_DEADLINE_ENTITY,
    CONF_DEV_START_AFTER,
    CONF_DEV_RUN_HOURS,
    CONF_DEV_SOC_SENSOR,
    CONF_DEV_CAPACITY,
    CONF_DEV_TARGET_SOC,
    CONF_DEV_INTERRUPTIBLE,
    CONF_DEV_AUTO_RESET,
    CONF_DEV_READY_STATES,
    CONF_DEV_READY_SENSOR,
    CONF_DEV_REQUIRE_ON,
    CONF_DEV_CURRENT_ENTITY,
    CONF_DEV_MIN_CURRENT,
    CONF_DEV_MAX_CURRENT,
    CONF_DEV_PHASES,
    CONF_DEV_SOLAR_ONLY_FILL,
    DEFAULT_UPDATE_INTERVAL,
    DEFAULT_MAX_GRID_POWER,
    DEFAULT_PRICE_ATTRIBUTE,
    DEFAULT_GRID_POWER,
    DEFAULT_PRICE_SENSOR,
    PRESET_DEVICES,
)


def _hub_schema(defaults: dict | None = None) -> vol.Schema:
    d = defaults or {}
    return vol.Schema(
        {
            vol.Required(
                CONF_GRID_POWER,
                default=d.get(CONF_GRID_POWER, DEFAULT_GRID_POWER),
            ): cv.string,
            vol.Optional(
                CONF_GRID_INVERTED, default=d.get(CONF_GRID_INVERTED, False)
            ): cv.boolean,
            vol.Required(
                CONF_PRICE_SENSOR,
                default=d.get(CONF_PRICE_SENSOR, DEFAULT_PRICE_SENSOR),
            ): cv.string,
            vol.Optional(
                CONF_PRICE_ATTRIBUTE,
                default=d.get(CONF_PRICE_ATTRIBUTE, DEFAULT_PRICE_ATTRIBUTE),
            ): cv.string,
            vol.Optional(
                CONF_MAX_GRID_POWER,
                default=d.get(CONF_MAX_GRID_POWER, DEFAULT_MAX_GRID_POWER),
            ): vol.All(vol.Coerce(int), vol.Range(min=1000)),
            vol.Optional(
                CONF_UPDATE_INTERVAL,
                default=d.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL),
            ): vol.All(vol.Coerce(int), vol.Range(min=10, max=300)),
        }
    )


def _device_schema(defaults: dict | None = None) -> vol.Schema:
    d = defaults or {}
    return vol.Schema(
        {
            vol.Required(CONF_DEV_NAME, default=d.get(CONF_DEV_NAME, "")): cv.string,
            vol.Optional(CONF_DEV_SWITCH, default=d.get(CONF_DEV_SWITCH, "")): cv.string,
            vol.Optional(
                CONF_DEV_START_METHOD, default=d.get(CONF_DEV_START_METHOD, "switch")
            ): vol.In(["switch", "select"]),
            vol.Optional(
                CONF_DEV_SELECT_ENTITY, default=d.get(CONF_DEV_SELECT_ENTITY, "")
            ): cv.string,
            vol.Optional(
                CONF_DEV_SELECT_OPTION, default=d.get(CONF_DEV_SELECT_OPTION, "run")
            ): cv.string,
            vol.Optional(
                CONF_DEV_RUN_SENSOR, default=d.get(CONF_DEV_RUN_SENSOR, "")
            ): cv.string,
            vol.Optional(
                CONF_DEV_RUN_SENSOR_STATES,
                default=",".join(d.get(CONF_DEV_RUN_SENSOR_STATES, [])),
            ): cv.string,
            vol.Required(
                CONF_DEV_POWER, default=d.get(CONF_DEV_POWER, 2000)
            ): vol.All(vol.Coerce(int), vol.Range(min=1)),
            vol.Required(
                CONF_DEV_PRIORITY, default=d.get(CONF_DEV_PRIORITY, 10)
            ): vol.All(vol.Coerce(int), vol.Range(min=1, max=99)),
            vol.Optional(
                CONF_DEV_DEADLINE, default=d.get(CONF_DEV_DEADLINE, "07:00")
            ): cv.string,
            vol.Optional(
                CONF_DEV_DEADLINE_ENTITY, default=d.get(CONF_DEV_DEADLINE_ENTITY, "")
            ): cv.string,
            vol.Optional(
                CONF_DEV_START_AFTER, default=d.get(CONF_DEV_START_AFTER, "")
            ): cv.string,
            vol.Optional(
                CONF_DEV_RUN_HOURS, default=d.get(CONF_DEV_RUN_HOURS, 2)
            ): vol.All(vol.Coerce(float), vol.Range(min=0, max=24)),
            vol.Optional(
                CONF_DEV_INTERRUPTIBLE, default=d.get(CONF_DEV_INTERRUPTIBLE, True)
            ): cv.boolean,
            vol.Optional(
                CONF_DEV_AUTO_RESET, default=d.get(CONF_DEV_AUTO_RESET, False)
            ): cv.boolean,
            vol.Optional(
                CONF_DEV_READY_SENSOR, default=d.get(CONF_DEV_READY_SENSOR, "")
            ): cv.string,
            vol.Optional(
                CONF_DEV_REQUIRE_ON, default=d.get(CONF_DEV_REQUIRE_ON, "")
            ): cv.string,
            vol.Optional(
                CONF_DEV_READY_STATES,
                default=",".join(d.get(CONF_DEV_READY_STATES, [])),
            ): cv.string,
            vol.Optional(
                CONF_DEV_SOC_SENSOR, default=d.get(CONF_DEV_SOC_SENSOR, "")
            ): cv.string,
            vol.Optional(
                CONF_DEV_CAPACITY, default=d.get(CONF_DEV_CAPACITY, 0)
            ): vol.All(vol.Coerce(float), vol.Range(min=0)),
            vol.Optional(
                CONF_DEV_TARGET_SOC, default=d.get(CONF_DEV_TARGET_SOC, 100)
            ): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
            vol.Optional(
                CONF_DEV_CURRENT_ENTITY, default=d.get(CONF_DEV_CURRENT_ENTITY, "")
            ): cv.string,
            vol.Optional(
                CONF_DEV_MIN_CURRENT, default=d.get(CONF_DEV_MIN_CURRENT, 0)
            ): vol.All(vol.Coerce(float), vol.Range(min=0, max=32)),
            vol.Optional(
                CONF_DEV_MAX_CURRENT, default=d.get(CONF_DEV_MAX_CURRENT, 0)
            ): vol.All(vol.Coerce(float), vol.Range(min=0, max=32)),
            vol.Optional(
                CONF_DEV_PHASES, default=d.get(CONF_DEV_PHASES, 1)
            ): vol.All(vol.Coerce(int), vol.Range(min=1, max=3)),
            vol.Optional(
                CONF_DEV_SOLAR_ONLY_FILL, default=d.get(CONF_DEV_SOLAR_ONLY_FILL, False)
            ): cv.boolean,
        }
    )


def _parse_device(user_input: dict) -> dict:
    """Maak het ruwe formulier schoon tot een opslagbaar apparaat-record."""
    states_raw = user_input.get(CONF_DEV_READY_STATES, "") or ""
    ready_states = [s.strip() for s in states_raw.split(",") if s.strip()]
    run_states_raw = user_input.get(CONF_DEV_RUN_SENSOR_STATES, "") or ""
    run_states = [s.strip() for s in run_states_raw.split(",") if s.strip()]
    return {
        CONF_DEV_NAME: user_input[CONF_DEV_NAME],
        CONF_DEV_SWITCH: user_input.get(CONF_DEV_SWITCH) or None,
        CONF_DEV_START_METHOD: user_input.get(CONF_DEV_START_METHOD, "switch"),
        CONF_DEV_SELECT_ENTITY: user_input.get(CONF_DEV_SELECT_ENTITY) or None,
        CONF_DEV_SELECT_OPTION: user_input.get(CONF_DEV_SELECT_OPTION) or None,
        CONF_DEV_RUN_SENSOR: user_input.get(CONF_DEV_RUN_SENSOR) or None,
        CONF_DEV_RUN_SENSOR_STATES: run_states,
        CONF_DEV_POWER: user_input[CONF_DEV_POWER],
        CONF_DEV_PRIORITY: user_input[CONF_DEV_PRIORITY],
        CONF_DEV_DEADLINE: user_input.get(CONF_DEV_DEADLINE) or None,
        CONF_DEV_DEADLINE_ENTITY: user_input.get(CONF_DEV_DEADLINE_ENTITY) or None,
        CONF_DEV_START_AFTER: user_input.get(CONF_DEV_START_AFTER) or None,
        CONF_DEV_RUN_HOURS: user_input.get(CONF_DEV_RUN_HOURS, 0),
        CONF_DEV_INTERRUPTIBLE: user_input.get(CONF_DEV_INTERRUPTIBLE, True),
        CONF_DEV_AUTO_RESET: user_input.get(CONF_DEV_AUTO_RESET, False),
        CONF_DEV_READY_SENSOR: user_input.get(CONF_DEV_READY_SENSOR) or None,
        CONF_DEV_REQUIRE_ON: user_input.get(CONF_DEV_REQUIRE_ON) or None,
        CONF_DEV_READY_STATES: ready_states,
        CONF_DEV_SOC_SENSOR: user_input.get(CONF_DEV_SOC_SENSOR) or None,
        CONF_DEV_CAPACITY: user_input.get(CONF_DEV_CAPACITY) or None,
        CONF_DEV_TARGET_SOC: user_input.get(CONF_DEV_TARGET_SOC, 100),
        CONF_DEV_CURRENT_ENTITY: user_input.get(CONF_DEV_CURRENT_ENTITY) or None,
        CONF_DEV_MIN_CURRENT: user_input.get(CONF_DEV_MIN_CURRENT, 0),
        CONF_DEV_MAX_CURRENT: user_input.get(CONF_DEV_MAX_CURRENT, 0),
        CONF_DEV_PHASES: user_input.get(CONF_DEV_PHASES, 1),
        CONF_DEV_SOLAR_ONLY_FILL: user_input.get(CONF_DEV_SOLAR_ONLY_FILL, False),
    }


class SlimLadenConfigFlow(ConfigFlow, domain=DOMAIN):
    """Eerste installatie: eerst de algemene instellingen, dan apparaten."""

    VERSION = 1

    def __init__(self) -> None:
        self._hub: dict = {}
        self._devices: list[dict] = []

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            self._hub = user_input
            return await self.async_step_preset()
        return self.async_show_form(step_id="user", data_schema=_hub_schema())

    async def async_step_preset(self, user_input=None):
        """Bied aan om de vooraf ingevulde apparaten over te nemen."""
        if user_input is not None:
            if user_input.get("gebruik_presets"):
                self._devices = [dict(d) for d in PRESET_DEVICES]
                data = dict(self._hub)
                data[CONF_DEVICES] = self._devices
                return self.async_create_entry(title="Slim Laden", data=data)
            return await self.async_step_device()
        return self.async_show_form(
            step_id="preset",
            data_schema=vol.Schema(
                {vol.Optional("gebruik_presets", default=True): cv.boolean}
            ),
        )

    async def async_step_device(self, user_input=None):
        """Voeg een apparaat toe; daarna kiezen: nog een, of klaar."""
        if user_input is not None:
            self._devices.append(_parse_device(user_input))
            return await self.async_step_add_more()
        return self.async_show_form(
            step_id="device",
            data_schema=_device_schema(),
            description_placeholders={"count": str(len(self._devices))},
        )

    async def async_step_add_more(self, user_input=None):
        if user_input is not None:
            if user_input.get("nog_een"):
                return await self.async_step_device()
            data = dict(self._hub)
            data[CONF_DEVICES] = self._devices
            return self.async_create_entry(title="Slim Laden", data=data)
        return self.async_show_form(
            step_id="add_more",
            data_schema=vol.Schema({vol.Optional("nog_een", default=False): cv.boolean}),
            description_placeholders={"count": str(len(self._devices))},
        )

    @staticmethod
    @callback
    def async_get_options_flow(entry: ConfigEntry) -> OptionsFlow:
        return SlimLadenOptionsFlow(entry)


class SlimLadenOptionsFlow(OptionsFlow):
    """Achteraf instellingen wijzigen of apparaten toevoegen."""

    def __init__(self, entry: ConfigEntry) -> None:
        self.entry = entry
        self._devices = list(entry.data.get(CONF_DEVICES, []))

    async def async_step_init(self, user_input=None):
        return self.async_show_menu(
            step_id="init",
            menu_options=["hub", "add_device"],
        )

    async def async_step_hub(self, user_input=None):
        if user_input is not None:
            new = dict(self.entry.data)
            new.update(user_input)
            self.hass.config_entries.async_update_entry(self.entry, data=new)
            return self.async_create_entry(title="", data={})
        return self.async_show_form(
            step_id="hub", data_schema=_hub_schema(dict(self.entry.data))
        )

    async def async_step_add_device(self, user_input=None):
        if user_input is not None:
            self._devices.append(_parse_device(user_input))
            new = dict(self.entry.data)
            new[CONF_DEVICES] = self._devices
            self.hass.config_entries.async_update_entry(self.entry, data=new)
            return self.async_create_entry(title="", data={})
        return self.async_show_form(
            step_id="add_device", data_schema=_device_schema()
        )
