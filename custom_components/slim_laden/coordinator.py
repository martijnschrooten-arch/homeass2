"""Coordinator: de motor die elke ronde alles uitleest en beslist."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_GRID_POWER,
    CONF_GRID_INVERTED,
    CONF_PRICE_SENSOR,
    CONF_PRICE_ATTRIBUTE,
    CONF_MAX_GRID_POWER,
    CONF_UPDATE_INTERVAL,
    CONF_PV_POWER_SENSOR,
    CONF_PV_POWER_THRESHOLD,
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
)
from .planner import Device, plan
from .const import REASON_DONE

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
        self._enabled: dict[str, bool] = {}      # 'mag zoeken' per apparaat
        self._search_switches: dict = {}         # verwijzing naar de knop-entiteiten
        self._build_devices()
        # Onthoud per apparaat wanneer het aan ging, om draaiuren te tellen.
        self._on_since: dict[str, object] = {}
        self._hours_today: dict[str, float] = {}
        self._last_reset_day = dt_util.now().date()
        # Persistente opslag zodat draaiuren een herstart overleven.
        self._store = Store(hass, 1, f"slim_laden_{entry.entry_id}")
        self._store_loaded = False

    async def async_load_state(self) -> None:
        """Laad opgeslagen draaiuren bij het opstarten."""
        if self._store_loaded:
            return
        data = await self._store.async_load()
        if data:
            self._hours_today = data.get("hours_today", {})
            saved_day = data.get("day")
            if saved_day:
                try:
                    from datetime import date
                    y, m, d = (int(x) for x in saved_day.split("-"))
                    self._last_reset_day = date(y, m, d)
                except (ValueError, AttributeError):
                    pass
            _LOGGER.debug("Slim Laden: draaiuren geladen: %s", self._hours_today)
        self._store_loaded = True

    async def _save_state(self) -> None:
        """Bewaar draaiuren, zodat een herstart de telling niet wist."""
        await self._store.async_save({
            "hours_today": self._hours_today,
            "day": self._last_reset_day.isoformat(),
        })

    def _cfg(self, key, default=None):
        return self.entry.options.get(key, self.entry.data.get(key, default))

    def set_device_enabled(self, name: str, enabled: bool) -> None:
        """Zet of een apparaat mag meedoen in de planning."""
        self._enabled[name] = enabled

    def is_device_enabled(self, name: str) -> bool:
        return self._enabled.get(name, True)

    def register_search_switch(self, name: str, entity) -> None:
        self._search_switches[name] = entity

    def set_device_deadline(self, name: str, hhmm: str) -> None:
        """Zet de verstelbare deadline (uu:mm) voor een apparaat."""
        for dev in self.devices:
            if dev.name == name:
                dev.deadline = hhmm
                break

    def set_device_start_after(self, name: str, hhmm: str | None) -> None:
        """Zet de 'niet eerder dan'-tijd (uu:mm) of None voor geen beperking."""
        for dev in self.devices:
            if dev.name == name:
                dev.start_after = hhmm
                break

    def _device_is_on(self, dev) -> bool:
        """Draait dit apparaat nu?

        Bij een select-apparaat (wasmachine/droger) kijken we naar de
        machinestatus-sensor, want een 'select' heeft geen aan/uit-stand.
        Bij een switch-apparaat naar de switch zelf.
        """
        if dev.run_sensor and dev.run_sensor_states:
            st = self.hass.states.get(dev.run_sensor)
            return st is not None and st.state in dev.run_sensor_states
        if dev.start_method == "select":
            # Geen run-sensor opgegeven: we kunnen 't niet zeker weten.
            return False
        sw = self.hass.states.get(dev.switch_entity)
        return sw is not None and sw.state == "on"

    async def _start_device(self, dev) -> None:
        """Start het apparaat volgens zijn methode."""
        if dev.start_method == "select" and dev.select_entity and dev.select_option:
            _LOGGER.info("Slim Laden start %s via %s -> %s",
                         dev.name, dev.select_entity, dev.select_option)
            await self.hass.services.async_call(
                "select", "select_option",
                {"entity_id": dev.select_entity, "option": dev.select_option},
                blocking=False,
            )
        else:
            _LOGGER.info("Slim Laden schakelt %s aan (%s)", dev.name, dev.switch_entity)
            await self.hass.services.async_call(
                "switch", "turn_on",
                {"entity_id": dev.switch_entity}, blocking=False,
            )

    async def _stop_device(self, dev) -> None:
        """Zet het apparaat uit. Alleen zinvol voor switch-apparaten;
        een select op 'run' kun je niet terugdraaien zonder het programma
        af te breken, dus voor select doen we niets."""
        if dev.start_method == "select":
            return
        _LOGGER.info("Slim Laden schakelt %s uit (%s)", dev.name, dev.switch_entity)
        await self.hass.services.async_call(
            "switch", "turn_off",
            {"entity_id": dev.switch_entity}, blocking=False,
        )

    def _build_devices(self) -> None:
        """Zet de opgeslagen config om naar Device-objecten."""
        self.devices: list[Device] = []
        for d in self._cfg(CONF_DEVICES, []) or []:
            self.devices.append(
                Device(
                    name=d[CONF_DEV_NAME],
                    switch_entity=d.get(CONF_DEV_SWITCH) or "",
                    start_method=d.get(CONF_DEV_START_METHOD, "switch"),
                    select_entity=d.get(CONF_DEV_SELECT_ENTITY) or None,
                    select_option=d.get(CONF_DEV_SELECT_OPTION) or None,
                    run_sensor=d.get(CONF_DEV_RUN_SENSOR) or None,
                    run_sensor_states=d.get(CONF_DEV_RUN_SENSOR_STATES, []) or [],
                    power=float(d[CONF_DEV_POWER]),
                    priority=int(d.get(CONF_DEV_PRIORITY, 10)),
                    deadline=d.get(CONF_DEV_DEADLINE) or None,
                    deadline_entity=d.get(CONF_DEV_DEADLINE_ENTITY) or None,
                    start_after=d.get(CONF_DEV_START_AFTER) or None,
                    run_hours=float(d.get(CONF_DEV_RUN_HOURS, 0) or 0),
                    interruptible=bool(d.get(CONF_DEV_INTERRUPTIBLE, True)),
                    auto_reset=bool(d.get(CONF_DEV_AUTO_RESET, False)),
                    ready_states=d.get(CONF_DEV_READY_STATES, []) or [],
                    ready_sensor=d.get(CONF_DEV_READY_SENSOR) or None,
                    require_on=d.get(CONF_DEV_REQUIRE_ON) or None,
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
            _LOGGER.debug("Slim Laden: nieuwe dag, draaiuren gereset")
            self._hours_today = {}
            self._last_reset_day = now.date()

    def _read_grid_surplus(self) -> float:
        """Lees het overschot in W. Positief = overschot beschikbaar."""
        grid_id = self._cfg(CONF_GRID_POWER)
        st = self.hass.states.get(grid_id)
        if st is None:
            _LOGGER.warning(
                "Slim Laden: netvermogen-sensor '%s' niet gevonden — reken met 0W overschot",
                grid_id,
            )
        net = _to_float(st, 0.0) or 0.0
        # Standaard: + = afname van net, - = teruglevering.
        # Overschot = -net. Bij een omgekeerde meter draaien we het om.
        if self._cfg(CONF_GRID_INVERTED, False):
            return net
        return -net

    def _read_prices(self) -> list[float] | None:
        price_id = self._cfg(CONF_PRICE_SENSOR)
        st = self.hass.states.get(price_id)
        if st is None:
            _LOGGER.warning(
                "Slim Laden: prijs-sensor '%s' niet gevonden — prijssturing uit",
                price_id,
            )
            return None
        attr = self._cfg(CONF_PRICE_ATTRIBUTE, DEFAULT_PRICE_ATTRIBUTE)
        prices = st.attributes.get(attr)
        if not prices:
            _LOGGER.warning(
                "Slim Laden: prijs-sensor '%s' heeft geen bruikbaar attribuut '%s'",
                price_id, attr,
            )
            return None
        try:
            # Twee vormen worden ondersteund:
            #  1) platte lijst getallen: [0.10, 0.11, ...]
            #  2) lijst van objecten met een 'price'-veld (ENTSO/Nordpool-stijl):
            #     [{"time": ..., "price": 0.10}, ...]
            out = []
            for p in prices:
                if isinstance(p, dict):
                    out.append(float(p.get("price")))
                else:
                    out.append(float(p))
            return out
        except (ValueError, TypeError):
            _LOGGER.warning(
                "Slim Laden: prijs-attribuut '%s' bevat geen herkenbare prijzen", attr
            )
            return None

    def _parse_deadline_state(self, state_obj) -> str | None:
        """Zet een tijd-helper om naar 'uu:mm'.

        Ondersteunt input_datetime (met of zonder datum) en time-helpers.
        Voorbeelden van state: '07:00:00', '2026-07-25 07:00:00', '07:00'.
        """
        raw = str(state_obj.state).strip()
        # Als er een datum voor staat, pak het tijddeel.
        if " " in raw:
            raw = raw.split(" ", 1)[1]
        elif "T" in raw:
            raw = raw.split("T", 1)[1]
        # Nu 'HH:MM' of 'HH:MM:SS' -> houd uu:mm.
        delen = raw.split(":")
        if len(delen) >= 2 and delen[0].isdigit() and delen[1].isdigit():
            return f"{int(delen[0]):02d}:{int(delen[1]):02d}"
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

            # Deadline-helper uitlezen: overrulet de vaste deadline als geldig.
            if dev.deadline_entity:
                hs = self.hass.states.get(dev.deadline_entity)
                if hs and hs.state not in (None, "unknown", "unavailable", ""):
                    dev.deadline = self._parse_deadline_state(hs)

        grid_surplus = self._read_grid_surplus()
        prices = self._read_prices()
        max_grid = self._cfg(CONF_MAX_GRID_POWER, DEFAULT_MAX_GRID_POWER)

        soc_values: dict[str, float | None] = {}
        ready_states: dict[str, str | None] = {}
        require_on_states: dict[str, bool] = {}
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
            if dev.require_on:
                ro = self.hass.states.get(dev.require_on)
                # Onbekend/afwezig -> behandel als 'niet aan' zodat we niet
                # per ongeluk starten terwijl de afstandsbediening uit staat.
                require_on_states[dev.name] = ro is not None and ro.state == "on"
            else:
                require_on_states[dev.name] = True

        # Alleen apparaten meenemen waarvan 'mag zoeken' aan staat.
        actieve_devices = [d for d in self.devices if self.is_device_enabled(d.name)]

        decisions = plan(
            now=now,
            devices=actieve_devices,
            grid_surplus_w=grid_surplus,
            max_grid_power=max_grid,
            prices=prices,
            soc_values=soc_values,
            ready_states=ready_states,
            require_on_states=require_on_states,
        )

        # Apparaten die uitgeschakeld zijn krijgen een 'uit'-beslissing,
        # zodat de kaart ze als gepauzeerd toont en ze niet blijven draaien.
        from .planner import Decision
        for d in self.devices:
            if not self.is_device_enabled(d.name):
                decisions.append(
                    Decision(d.name, False, "gepauzeerd", 0.0, "mag niet zoeken")
                )
                if self.active and self._device_is_on(d) and d.interruptible:
                    await self._stop_device(d)

        # Staat de hoofdschakelaar uit? Dan wél de beslissingen tonen,
        # maar niets schakelen — de gebruiker heeft dan handmatige controle.
        if not self.active:
            return {dec.device: dec for dec in decisions}

        # Voer de beslissingen uit: schakel elke switch naar de gewenste stand.
        for dec in decisions:
            dev = next((d for d in self.devices if d.name == dec.device), None)
            if dev is None:
                continue
            is_on = self._device_is_on(dev)

            # Niet-onderbreekbaar apparaat dat al draait laten we met rust
            # zolang het nog moet draaien — anders breken we het programma af.
            # Voor select-apparaten geldt dit sowieso: eenmaal gestart niet
            # opnieuw 'run' sturen.
            if not dev.interruptible and is_on and dec.hours_needed > 0:
                continue

            if dec.should_run and not is_on:
                # Eerst de laadstroom zetten (indien regelbaar), dan starten.
                if dec.set_current is not None and dev.current_entity:
                    await self.hass.services.async_call(
                        "number", "set_value",
                        {"entity_id": dev.current_entity, "value": dec.set_current},
                        blocking=False,
                    )
                await self._start_device(dev)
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
                    await self._stop_device(dev)

        # Auto-reset: apparaten met auto_reset waarvan de klus klaar is,
        # zetten hun eigen 'mag zoeken'-knop weer uit (eenmalig gebruik).
        for dec in decisions:
            if dec.reason != REASON_DONE:
                continue
            dev = next((d for d in self.devices if d.name == dec.device), None)
            if dev and dev.auto_reset and self.is_device_enabled(dev.name):
                sw = self._search_switches.get(dev.name)
                if sw is not None:
                    sw.force_off()

        # Logging: één regel per ronde met de beslissing per apparaat.
        # Zichtbaar door in configuration.yaml het logniveau op debug te zetten:
        #   logger:
        #     logs:
        #       custom_components.slim_laden: debug
        if _LOGGER.isEnabledFor(logging.DEBUG):
            samenvatting = ", ".join(
                f"{d.device}={'AAN' if d.should_run else 'uit'}({d.reason})"
                for d in decisions
            )
            _LOGGER.debug(
                "Slim Laden ronde | overschot=%.0fW actief=%s | %s",
                grid_surplus, self.active, samenvatting,
            )

        # Draaiuren bewaren zodat een herstart de telling niet wist.
        await self._save_state()

        return {dec.device: dec for dec in decisions}
