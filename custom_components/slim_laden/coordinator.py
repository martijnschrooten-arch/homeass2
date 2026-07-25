"""Coordinator: de motor die elke ronde alles uitleest en beslist."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    CONF_GRID_POWER,
    CONF_GRID_INVERTED,
    CONF_PRICE_SENSOR,
    CONF_PRICE_ATTRIBUTE,
    CONF_MAX_GRID_POWER,
    CONF_UPDATE_INTERVAL,
    CONF_DEVICES,
    CONF_DEV_NAME,
    CONF_DEV_SWITCH,
    CONF_DEV_POWER,
    CONF_DEV_PRIORITY,
    CONF_DEV_DEADLINE,
    CONF_DEV_RUN_HOURS,
    CONF_DEV_SOC_SENSOR,
    CONF_DEV_CAPACITY,
    CONF_DEV_TARGET_SOC,
    CONF_DEV_INTERRUPTIBLE,
    CONF_DEV_READY_STATES,
    CONF_DEV_READY_SENSOR,
    CONF_DEV_CURRENT_ENTITY,
    CONF_DEV_MIN_CURRENT,
    CONF_DEV_MAX_CURRENT,
    CONF_DEV_PHASES,
    CONF_DEV_SOLAR_ONLY_FILL,
    DEFAULT_UPDATE_INTERVAL,
    DEFAULT_MAX_GRID_POWER,
    DEFAULT_PRICE_ATTRIBUTE,
)
from .planner import Device, plan

_LOGGER = logging.getLogger(__name__)


def _to_float(state_obj, default=None):
    """Veilig een HA-state naar float. None/unknown/unavailable -> default."""
    if state_obj is None:
        return default
    val = state_obj.state
    if val in (None, "unknown", "unavailable", ""):
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


class SlimLadenCoordinator(DataUpdateCoordinator):
    """Houdt de beslissingen bij en voert ze uit."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        interval = entry.options.get(
            CONF_UPDATE_INTERVAL,
            entry.data.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL),
        )
        super().__init__(
            hass,
            _LOGGER,
            name="Slim Laden",
            update_interval=timedelta(seconds=interval),
        )
        self.entry = entry
        self.active = True  # wordt gestuurd door de hoofdschakelaar
        self._build_devices()
        # Onthoud per apparaat wanneer het aan ging, om draaiuren te tellen.
        self._on_since: dict[str, object] = {}
        self._hours_today: dict[str, float] = {}
        self._last_reset_day = dt_util.now().date()

    def _cfg(self, key, default=None):
        return self.entry.options.get(key, self.entry.data.get(key, default))

    def _build_devices(self) -> None:
        """Zet de opgeslagen config om naar Device-objecten."""
        self.devices: list[Device] = []
        for d in self._cfg(CONF_DEVICES, []) or []:
            self.devices.append(
                Device(
                    name=d[CONF_DEV_NAME],
                    switch_entity=d[CONF_DEV_SWITCH],
                    power=float(d[CONF_DEV_POWER]),
                    priority=int(d.get(CONF_DEV_PRIORITY, 10)),
                    deadline=d.get(CONF_DEV_DEADLINE) or None,
                    run_hours=float(d.get(CONF_DEV_RUN_HOURS, 0) or 0),
                    interruptible=bool(d.get(CONF_DEV_INTERRUPTIBLE, True)),
                    ready_states=d.get(CONF_DEV_READY_STATES, []) or [],
                    ready_sensor=d.get(CONF_DEV_READY_SENSOR) or None,
                    soc_sensor=d.get(CONF_DEV_SOC_SENSOR) or None,
                    capacity_kwh=(
                        float(d[CONF_DEV_CAPACITY])
                        if d.get(CONF_DEV_CAPACITY)
                        else None
                    ),
                    target_soc=float(d.get(CONF_DEV_TARGET_SOC, 100) or 100),
                    current_entity=d.get(CONF_DEV_CURRENT_ENTITY) or None,
                    min_current=float(d.get(CONF_DEV_MIN_CURRENT, 0) or 0),
                    max_current=float(d.get(CONF_DEV_MAX_CURRENT, 0) or 0),
                    phases=int(d.get(CONF_DEV_PHASES, 1) or 1),
                    solar_prefer=bool(d.get(CONF_DEV_SOLAR_ONLY_FILL, False)),
                )
            )

    def _reset_daily_if_needed(self, now) -> None:
        """Op een nieuwe dag beginnen de draaiuren weer bij nul."""
        if now.date() != self._last_reset_day:
            self._hours_today = {}
            self._last_reset_day = now.date()

    def _read_grid_surplus(self) -> float:
        """Lees het overschot in W. Positief = overschot beschikbaar."""
        st = self.hass.states.get(self._cfg(CONF_GRID_POWER))
        net = _to_float(st, 0.0) or 0.0
        # Standaard: + = afname van net, - = teruglevering.
        # Overschot = -net. Bij een omgekeerde meter draaien we het om.
        if self._cfg(CONF_GRID_INVERTED, False):
            return net
        return -net

    def _read_prices(self) -> list[float] | None:
        st = self.hass.states.get(self._cfg(CONF_PRICE_SENSOR))
        if st is None:
            return None
        attr = self._cfg(CONF_PRICE_ATTRIBUTE, DEFAULT_PRICE_ATTRIBUTE)
        prices = st.attributes.get(attr)
        if not prices:
            return None
        try:
            return [float(p) for p in prices]
        except (ValueError, TypeError):
            return None

    async def _async_update_data(self):
        now = dt_util.now()
        self._reset_daily_if_needed(now)

        # Tel draaiuren op voor apparaten die sinds vorige ronde aan stonden.
        for dev in self.devices:
            sw = self.hass.states.get(dev.switch_entity)
            is_on = sw is not None and sw.state == "on"
            if is_on and dev.name in self._on_since:
                delta = (now - self._on_since[dev.name]).total_seconds() / 3600.0
                self._hours_today[dev.name] = self._hours_today.get(dev.name, 0.0) + delta
            self._on_since[dev.name] = now if is_on else None
            dev.hours_run_today = self._hours_today.get(dev.name, 0.0)

        grid_surplus = self._read_grid_surplus()
        prices = self._read_prices()
        max_grid = self._cfg(CONF_MAX_GRID_POWER, DEFAULT_MAX_GRID_POWER)

        soc_values: dict[str, float | None] = {}
        ready_states: dict[str, str | None] = {}
        for dev in self.devices:
            if dev.soc_sensor:
                soc_values[dev.name] = _to_float(
                    self.hass.states.get(dev.soc_sensor)
                )
            else:
                soc_values[dev.name] = None
            if dev.ready_sensor:
                rs = self.hass.states.get(dev.ready_sensor)
                ready_states[dev.name] = rs.state if rs else None
            else:
                ready_states[dev.name] = None

        decisions = plan(
            now=now,
            devices=self.devices,
            grid_surplus_w=grid_surplus,
            max_grid_power=max_grid,
            prices=prices,
            soc_values=soc_values,
            ready_states=ready_states,
        )

        # Staat de hoofdschakelaar uit? Dan wél de beslissingen tonen,
        # maar niets schakelen — de gebruiker heeft dan handmatige controle.
        if not self.active:
            return {dec.device: dec for dec in decisions}

        # Voer de beslissingen uit: schakel elke switch naar de gewenste stand.
        for dec in decisions:
            dev = next((d for d in self.devices if d.name == dec.device), None)
            if dev is None:
                continue
            sw = self.hass.states.get(dev.switch_entity)
            is_on = sw is not None and sw.state == "on"

            # Niet-onderbreekbaar apparaat dat al draait laten we met rust
            # zolang het nog moet draaien — anders breken we het programma af.
            if not dev.interruptible and is_on and dec.hours_needed > 0:
                continue

            if dec.should_run and not is_on:
                # Eerst de laadstroom zetten (indien regelbaar), dan aanzetten.
                if dec.set_current is not None and dev.current_entity:
                    await self.hass.services.async_call(
                        "number", "set_value",
                        {"entity_id": dev.current_entity, "value": dec.set_current},
                        blocking=False,
                    )
                await self.hass.services.async_call(
                    "switch", "turn_on",
                    {"entity_id": dev.switch_entity}, blocking=False,
                )
            elif dec.should_run and is_on:
                # Draait al: alleen de laadstroom bijstellen als die veranderde.
                if dec.set_current is not None and dev.current_entity:
                    cur = self.hass.states.get(dev.current_entity)
                    huidige = _to_float(cur)
                    if huidige is None or abs(huidige - dec.set_current) >= 1:
                        await self.hass.services.async_call(
                            "number", "set_value",
                            {"entity_id": dev.current_entity, "value": dec.set_current},
                            blocking=False,
                        )
            elif not dec.should_run and is_on:
                # Onderbreekbaar? Dan mag hij uit. Anders (witgoed) niet
                # forceren als hij al bezig is aan zijn programma.
                if dev.interruptible:
                    await self.hass.services.async_call(
                        "switch", "turn_off",
                        {"entity_id": dev.switch_entity}, blocking=False,
                    )

        return {dec.device: dec for dec in decisions}
