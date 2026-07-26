"""Beslissingslogica voor Slim Laden.

Dit is het hart van de integratie. Elke ronde beslist deze module per
apparaat of het NU moet draaien, en waarom. De volgorde van redeneren
weerspiegelt precies de wens:

  1. Is er genoeg eigen zon-overschot? -> draaien op zon (gratis).
  2. Nee, maar de deadline nadert en dit is een van de goedkoopste
     resterende uren? -> draaien op net.
  3. Nee, maar we MOETEN nog draaien voor de deadline en er is geen
     goedkoper moment meer over? -> draaien (deadline dwingt af).
  4. Anders -> wachten.

Alles wordt begrensd door de aansluiting: hoger geprioriteerde apparaten
krijgen eerst ruimte, en samen mogen ze de aansluitgrens niet overschrijden.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from .const import (
    REASON_SOLAR,
    REASON_CHEAP,
    REASON_DEADLINE,
    REASON_WAIT,
    REASON_DONE,
    REASON_IDLE,
    REASON_BLOCKED_GRID,
)


@dataclass
class Device:
    """Runtime-weergave van een geconfigureerd apparaat."""

    name: str
    switch_entity: str
    start_method: str                 # 'switch' of 'select'
    select_entity: str | None         # select-entiteit bij methode 'select'
    select_option: str | None         # optie om te kiezen, bijv. 'run'
    run_sensor: str | None            # sensor die toont of het apparaat draait
    run_sensor_states: list[str]      # statussen die 'draait nu' betekenen
    power: float                      # W wanneer aan
    priority: int                     # lager = belangrijker
    deadline: str | None              # "07:00" of None (vaste terugval)
    deadline_entity: str | None       # helper die de deadline per keer overrulet
    start_after: str | None           # "niet eerder dan" tijd, of None
    run_hours: float                  # benodigde draaiuren
    interruptible: bool
    auto_reset: bool                  # zoek-knop uit als apparaat klaar is
    ready_states: list[str]           # statussen die "wil stroom" betekenen
    ready_sensor: str | None
    require_on: str | None            # binary_sensor die 'on' moet zijn, anders overslaan
    soc_sensor: str | None
    capacity_kwh: float | None
    target_soc: float
    # regelbaar vermogen (laadpaal):
    current_entity: str | None = None   # number-entiteit voor laadstroom
    min_current: float = 0.0            # min A (0 = niet regelbaar)
    max_current: float = 0.0            # max A
    phases: int = 1
    solar_prefer: bool = False          # zon meepakken, min. bijpassen uit net
    # runtime:
    hours_run_today: float = 0.0      # al gedraaide uren vandaag
    currently_on: bool = False

    @property
    def regelbaar(self) -> bool:
        return bool(self.current_entity and self.min_current > 0 and self.max_current > 0)

    def amps_to_watt(self, amps: float) -> float:
        from .const import VOLTAGE_PER_PHASE
        return amps * VOLTAGE_PER_PHASE * self.phases

    @property
    def min_power(self) -> float:
        return self.amps_to_watt(self.min_current) if self.regelbaar else self.power

    @property
    def max_power(self) -> float:
        return self.amps_to_watt(self.max_current) if self.regelbaar else self.power


@dataclass
class Decision:
    """Uitkomst per apparaat voor deze ronde."""

    device: str
    should_run: bool
    reason: str
    hours_needed: float
    detail: str = ""
    # voor regelbare apparaten: toegewezen vermogen en laadstroom
    assigned_power: float | None = None   # W dat we dit apparaat gunnen
    set_current: float | None = None      # A om op de number-entiteit te zetten


def _needs_to_run(device: Device, soc_value: float | None) -> float:
    """Bepaal hoeveel uur dit apparaat nog moet draaien.

    Bij een auto met accu-sensor rekenen we het tekort uit; anders
    gebruiken we de vaste run_hours minus wat al gedraaid is.
    """
    if device.soc_sensor and device.capacity_kwh and soc_value is not None:
        tekort_kwh = max(0.0, (device.target_soc - soc_value) / 100.0 * device.capacity_kwh)
        if device.power <= 0:
            return 0.0
        return round(tekort_kwh / (device.power / 1000.0), 2)
    return max(0.0, device.run_hours - device.hours_run_today)


def _device_wants_power(device: Device, ready_state: str | None) -> bool:
    """Staat het apparaat klaar om stroom te ontvangen?

    Voor een auto: alleen als de laadmodus in ready_states zit.
    Voor witgoed zonder statussensor: altijd (de deadline stuurt het).
    """
    if device.ready_sensor and device.ready_states:
        return ready_state in device.ready_states
    return True


def _hours_until_deadline(now: datetime, deadline: str | None) -> float | None:
    """Uren tot de deadline. Deadline geldt voor het eerstvolgende voorkomen."""
    if not deadline:
        return None
    try:
        hh, mm = (int(x) for x in deadline.split(":"))
    except ValueError:
        return None
    target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return (target - now).total_seconds() / 3600.0


def _before_start_after(now: datetime, start_after: str | None, deadline: str | None = None) -> bool:
    """True als we NU vóór de 'niet eerder dan'-tijd zitten.

    Slim omgaan met nachtvensters: als de starttijd 's avonds is (bijv. 22:00)
    en de deadline de volgende ochtend (07:00), dan hoort 04:00 's nachts ná
    de starttijd te vallen, niet ervoor. We bepalen daarom of we ons in het
    venster [start_after .. deadline] bevinden.
    """
    if not start_after:
        return False
    try:
        sh, sm = (int(x) for x in start_after.split(":"))
    except ValueError:
        return False
    grens = now.replace(hour=sh, minute=sm, second=0, microsecond=0)

    # Bepaal of het een nachtvenster is: starttijd later op de klok dan deadline.
    nacht = False
    if deadline:
        try:
            dh, dm = (int(x) for x in deadline.split(":"))
            nacht = (sh, sm) > (dh, dm)
        except ValueError:
            pass

    if nacht:
        # Nachtvenster: we zijn 'ervoor' alleen overdag, tussen deadline en
        # starttijd. Na de starttijd (avond) en in de vroege ochtend (vóór
        # deadline) zijn we erin/erna en mag het draaien.
        dh, dm = (int(x) for x in deadline.split(":"))
        deadline_moment = now.replace(hour=dh, minute=dm, second=0, microsecond=0)
        # 'Ervoor' = na de deadline van vanochtend én vóór de starttijd vanavond.
        return deadline_moment <= now < grens

    # Gewoon dagvenster.
    return now < grens


def _cheapest_window_now(
    prices: list[float] | None,
    now: datetime,
    hours_until_deadline: float | None,
    hours_needed: float,
) -> tuple[bool, str]:
    """Is DIT uur een van de goedkoopste uren die we nog nodig hebben
    voordat de deadline valt?

    prices is een lijst met het prijstarief per uur, index 0 = huidig uur.
    We kijken hoeveel uur er nog zijn tot de deadline, sorteren die op
    prijs, en nemen de goedkoopste `hours_needed` daarvan. Zit het
    huidige uur (index 0) daarin, dan is nu een goed moment.
    """
    if not prices or hours_needed <= 0:
        return False, "geen prijsdata of niets nodig"

    # Hoeveel uur kijken we vooruit? Tot de deadline, of de hele reeks.
    horizon = len(prices)
    if hours_until_deadline is not None:
        horizon = min(horizon, max(1, int(round(hours_until_deadline))))

    venster = list(enumerate(prices[:horizon]))  # [(uur_index, prijs), ...]
    if not venster:
        return False, "geen venster"

    # Sorteer op prijs, pak de goedkoopste `hours_needed` uren.
    nodig = max(1, int(round(hours_needed)))
    goedkoopste = sorted(venster, key=lambda x: x[1])[:nodig]
    goedkoopste_indices = {i for i, _ in goedkoopste}

    # Extra rem: als het huidige uur duurder is dan het gemiddelde van het
    # venster, is het geen "goed" moment — ook al valt het formeel in de
    # goedkoopste N omdat er weinig uren over zijn. De deadline-stap (die
    # vóór deze komt) zorgt dat een echt noodzakelijke run alsnog doorgaat.
    gemiddelde = sum(p for _, p in venster) / len(venster)
    huidige_prijs = prices[0]

    if 0 in goedkoopste_indices and huidige_prijs <= gemiddelde:
        return True, f"nu {huidige_prijs:.3f} €/kWh, bij de goedkoopste {nodig} u"
    return False, f"nu {huidige_prijs:.3f} €/kWh, niet goedkoop genoeg"


def plan(
    now: datetime,
    devices: list[Device],
    grid_surplus_w: float,
    max_grid_power: float,
    prices: list[float] | None,
    soc_values: dict[str, float | None],
    ready_states: dict[str, str | None],
    require_on_states: dict[str, bool] | None = None,
) -> list[Decision]:
    """Bepaal voor alle apparaten of ze nu mogen draaien.

    grid_surplus_w: positief = er wordt teruggeleverd (overschot beschikbaar).
    Apparaten worden op prioriteit afgehandeld, zodat de belangrijkste
    eerst het overschot en de aansluitruimte krijgen.
    """
    beslissingen: list[Decision] = []
    resterend_overschot = max(0.0, grid_surplus_w)
    # Grid-ruimte die nog vrij is voordat we de aansluiting raken.
    # Apparaten die AL aan staan tellen we niet dubbel; de coordinator
    # levert grid_surplus t.o.v. de huidige situatie.
    grid_ruimte = max_grid_power
    require_on_states = require_on_states or {}

    for device in sorted(devices, key=lambda d: d.priority):
        soc = soc_values.get(device.name)
        ready = ready_states.get(device.name)

        hours_needed = _needs_to_run(device, soc)

        # Klaar of geen vraag?
        if hours_needed <= 0:
            beslissingen.append(
                Decision(device.name, False, REASON_DONE, 0.0, "niets meer nodig")
            )
            continue

        # Vereiste 'aan'-voorwaarde (bijv. afstandsbediening moet aan staan).
        # Staat die niet aan, dan kan het apparaat sowieso niet starten.
        if device.require_on and not require_on_states.get(device.name, True):
            beslissingen.append(
                Decision(device.name, False, REASON_IDLE, hours_needed,
                         "afstandsbediening staat uit")
            )
            continue

        if not _device_wants_power(device, ready):
            beslissingen.append(
                Decision(device.name, False, REASON_IDLE, hours_needed,
                         "apparaat staat niet klaar")
            )
            continue

        # Past dit apparaat nog binnen de aansluiting?
        if device.power > grid_ruimte:
            beslissingen.append(
                Decision(device.name, False, REASON_BLOCKED_GRID, hours_needed,
                         "geen ruimte binnen aansluiting")
            )
            continue

        tot_deadline = _hours_until_deadline(now, device.deadline)

        # 'Niet eerder dan'-tijd: vóór dat moment wacht het apparaat, tenzij
        # de deadline al zo dringt dat het anders niet meer op tijd klaar is.
        if _before_start_after(now, device.start_after, device.deadline):
            deadline_dringt = (
                tot_deadline is not None and tot_deadline <= hours_needed + 0.25
            )
            if not deadline_dringt:
                beslissingen.append(
                    Decision(device.name, False, REASON_WAIT, hours_needed,
                             f"wacht op starttijd {device.start_after}")
                )
                continue

        # --- Stap 1: zon-overschot ---
        if device.regelbaar and device.solar_prefer:
            # Regelbaar apparaat (laadpaal): pak zoveel zon als er is.
            # Wat het overschot niet dekt tot het minimum, vullen we uit net.
            zon_beschikbaar = min(resterend_overschot, device.max_power, grid_ruimte)

            if zon_beschikbaar >= device.min_power:
                # Genoeg zon om op z'n minst het minimum op zon te draaien.
                toegewezen = zon_beschikbaar
                amps = toegewezen / (device.amps_to_watt(1) or 1)
                amps = max(device.min_current, min(device.max_current, round(amps)))
                toegewezen = device.amps_to_watt(amps)
                resterend_overschot = max(0.0, resterend_overschot - toegewezen)
                grid_ruimte -= toegewezen
                beslissingen.append(
                    Decision(device.name, True, REASON_SOLAR, hours_needed,
                             f"{amps:.0f}A op zon ({toegewezen:.0f} W)",
                             assigned_power=toegewezen, set_current=amps)
                )
                continue

            # Niet genoeg zon voor het minimum. Nu telt de keuze:
            # "min. bijpassen uit net" -> alleen doen als het OOK een goedkoop
            # net-uur is of de deadline dwingt. Anders wachten op beter moment.
            # We laten stap 2/3 hieronder dat bepalen, met het MINIMUM vermogen.
            benodigd_vermogen = device.min_power
        else:
            benodigd_vermogen = device.power
            # Vast apparaat: draait het (bijna) volledig op zon?
            if resterend_overschot >= device.power * 0.9:
                resterend_overschot -= device.power
                grid_ruimte -= device.power
                beslissingen.append(
                    Decision(device.name, True, REASON_SOLAR, hours_needed,
                             f"{resterend_overschot + device.power:.0f} W overschot",
                             assigned_power=device.power)
                )
                continue

        # Past het benodigde (minimum) vermogen nog binnen de aansluiting?
        if benodigd_vermogen > grid_ruimte:
            beslissingen.append(
                Decision(device.name, False, REASON_BLOCKED_GRID, hours_needed,
                         "geen ruimte binnen aansluiting")
            )
            continue

        # --- Stap 2: deadline dwingt af (gaat vóór de prijs) ---
        if tot_deadline is not None and tot_deadline <= hours_needed + 0.25:
            grid_ruimte -= benodigd_vermogen
            te_laat = tot_deadline < hours_needed
            detail = f"nog {tot_deadline:.1f} u tot deadline, {hours_needed:.1f} u nodig"
            if te_laat:
                detail += " — LET OP: haalt deadline niet meer"
            dec = Decision(device.name, True, REASON_DEADLINE, hours_needed, detail,
                           assigned_power=benodigd_vermogen)
            if device.regelbaar:
                dec.set_current = device.min_current
            beslissingen.append(dec)
            continue

        # --- Stap 3: goedkoopste net-uur ---
        goedkoop, detail = _cheapest_window_now(
            prices, now, tot_deadline, hours_needed
        )
        if goedkoop:
            # Op een goedkoop net-uur laden we op VOL vermogen (snel klaar),
            # plus eventueel zon die er toch is.
            if device.regelbaar:
                vermogen = min(device.max_power, grid_ruimte)
                amps = max(device.min_current,
                           min(device.max_current, round(vermogen / (device.amps_to_watt(1) or 1))))
                vermogen = device.amps_to_watt(amps)
                grid_ruimte -= vermogen
                beslissingen.append(
                    Decision(device.name, True, REASON_CHEAP, hours_needed,
                             f"{detail}, {amps:.0f}A",
                             assigned_power=vermogen, set_current=amps)
                )
            else:
                grid_ruimte -= device.power
                beslissingen.append(
                    Decision(device.name, True, REASON_CHEAP, hours_needed, detail,
                             assigned_power=device.power)
                )
            continue

        # --- Anders: wachten ---
        beslissingen.append(
            Decision(device.name, False, REASON_WAIT, hours_needed, detail)
        )

    return beslissingen
