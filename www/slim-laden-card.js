/**
 * Slim Laden Card — een custom Lovelace-kaart voor de Slim Laden integratie.
 *
 * Toont per apparaat waar de stroom nu vandaan komt (zon / goedkoop net /
 * wachten), plus laadstroom voor regelbare apparaten, en de hoofdschakelaar.
 *
 * Lit wordt hergebruikt uit Home Assistant zelf: we pakken de LitElement-
 * basisklasse plus html en css uit een bestaand HA-element. Geen internet en
 * geen aparte import nodig.
 */

// Leen LitElement, html en css uit een bestaand HA-element. Dit is de
// methode uit de officiële Home Assistant-ontwikkeldocumentatie en werkt
// zonder internet of aparte import.
//
// Belangrijk: bij het laden van de pagina bestaat ha-panel-lovelace soms nog
// niet. We wachten daarom tot het beschikbaar is, anders zou de kaart zich
// niet registreren ("Custom element doesn't exist").
async function getLitElement() {
  let base = customElements.get("ha-panel-lovelace");
  if (!base) {
    await customElements.whenDefined("ha-panel-lovelace");
    base = customElements.get("ha-panel-lovelace");
  }
  return Object.getPrototypeOf(base);
}

const LitElement = await getLitElement();
const html = LitElement.prototype.html;
const css = LitElement.prototype.css;

// --- Betekenis per status: kleur, label, icoon ---------------------------
// De kleur codeert de energiebron, niet de decoratie:
//   zon        = warm amber   (eigen, gratis)
//   goedkoop   = koel teal    (net, maar goedkoop)
//   deadline   = gedempt rood (moet nu, ongeacht prijs)
//   wachten    = grijsblauw   (bewust niets doen)
//   klaar      = zacht groen  (doel bereikt)
const STATES = {
  zon:             { label: "Op zon",        color: "#E8A33D", glow: "#F6C979", icon: "M12 7a5 5 0 100 10 5 5 0 000-10zM12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" },
  goedkoop_net:    { label: "Goedkoop net",  color: "#3FA7A0", glow: "#6FD3CC", icon: "M13 2L3 14h6l-2 8 10-12h-6l2-8z" },
  deadline_nadert: { label: "Deadline",      color: "#D06B62", glow: "#E89A93", icon: "M12 8v5l3 2M12 3a9 9 0 100 18 9 9 0 000-18z" },
  wachten:         { label: "Wacht",         color: "#7C8AA0", glow: "#A3AEC0", icon: "M8 5v14M16 5v14" },
  klaar:           { label: "Klaar",         color: "#5DAE7E", glow: "#8FCBA6", icon: "M5 12l5 5L20 7" },
  geen_vraag:      { label: "Rust",          color: "#5A6675", glow: "#7C8AA0", icon: "M21 12.8A9 9 0 1111.2 3 7 7 0 0021 12.8z" },
  aansluiting_vol: { label: "Wacht op ruimte", color: "#B98A3E", glow: "#D6AE6A", icon: "M12 9v4M12 17h.01M10.3 3.9L1.8 18a2 2 0 001.7 3h17a2 2 0 001.7-3L14.7 3.9a2 2 0 00-3.4 0z" },
};

class SlimLadenCard extends LitElement {
  static get properties() {
    return { hass: {}, _config: {} };
  }

  // HA roept dit aan bij het opzetten. We verwachten een lijst apparaten,
  // of we leiden ze af uit alle sensor.*_status entiteiten.
  setConfig(config) {
    this._config = config;
  }

  // Bronnen voor de advies-grafiek (optioneel).
  _priceEntity() {
    return this._config.price_entity || "sensor.entso_average_electricity_price";
  }
  _priceAttr() {
    return this._config.price_attribute || "prices";
  }
  _forecastEntity() {
    return (
      this._config.forecast_entity ||
      "sensor.solcast_pv_forecast_forecast_next_x_hours"
    );
  }
  _forecastAttr() {
    return this._config.forecast_attribute || "forecast";
  }

  // Haal de prijzen als platte lijst getallen, ongeacht de vorm.
  _priceList() {
    const obj = this.hass.states[this._priceEntity()];
    if (!obj) return null;
    const raw = obj.attributes[this._priceAttr()];
    if (!raw || !raw.length) return null;
    return raw.map((p) =>
      typeof p === "object" && p !== null ? Number(p.price) : Number(p)
    );
  }

  getCardSize() {
    return 1 + (this._devices().length || 1);
  }

  _masterEntity() {
    return this._config.master || "switch.slim_laden_actief";
  }

  // Vind de status-sensoren: expliciet geconfigureerd, of automatisch.
  _devices() {
    if (this._config.devices && this._config.devices.length) {
      return this._config.devices;
    }
    if (!this.hass) return [];
    return Object.keys(this.hass.states)
      .filter((id) => id.startsWith("sensor.") && id.endsWith("_status"))
      .filter((id) => {
        const a = this.hass.states[id].attributes;
        return "moet_draaien" in a; // alleen onze sensoren
      });
  }

  _toggleMaster() {
    this.hass.callService("switch", "toggle", {
      entity_id: this._masterEntity(),
    });
  }

  _openMore(entity) {
    const e = new Event("hass-more-info", { bubbles: true, composed: true });
    e.detail = { entityId: entity };
    this.dispatchEvent(e);
  }

  render() {
    if (!this.hass || !this._config) return html``;

    const master = this.hass.states[this._masterEntity()];
    const actief = master && master.state === "on";
    const devices = this._devices();

    return html`
      <ha-card>
        <div class="head">
          <div class="title">
            <span class="dot ${actief ? "on" : "off"}"></span>
            Slim Laden
          </div>
          <button
            class="master ${actief ? "on" : "off"}"
            @click=${this._toggleMaster}
            title="Slim Laden ${actief ? "actief" : "gepauzeerd"}"
          >
            ${actief ? "Actief" : "Gepauzeerd"}
          </button>
        </div>

        ${devices.length === 0
          ? html`<div class="empty">
              Nog geen apparaten gevonden. Voeg ze toe in de integratie, of
              geef ze op met <code>devices:</code> in de kaart.
            </div>`
          : devices.map((id) => this._row(id))}

        ${this._adviceGraph()}
      </ha-card>
    `;
  }

  _row(entityId) {
    const st = this.hass.states[entityId];
    if (!st) {
      return html`<div class="row missing">${entityId} niet gevonden</div>`;
    }
    const reason = st.state;
    const meta = STATES[reason] || STATES.wachten;
    const a = st.attributes;
    const naam = (a.friendly_name || entityId).replace(/ status$/i, "");
    const draait = a.moet_draaien === true;
    const uren = a.uren_nodig;
    const amps = a.laadstroom_a;
    const watt = a.toegewezen_vermogen_w;

    // Bijbehorende zoek-knop: sensor.x_status -> switch.x_mag_zoeken
    const basis = entityId.replace(/^sensor\./, "").replace(/_status$/, "");
    const zoekId = `switch.${basis}_mag_zoeken`;
    const zoekSt = this.hass.states[zoekId];
    const magZoeken = zoekSt ? zoekSt.state === "on" : null;

    // Laadbalk voor regelbare apparaten: aandeel van de max (16A ~ vol).
    const ampPct = amps ? Math.min(100, (amps / 16) * 100) : 0;

    // Deadline: de integratie maakt zelf een time-entiteit aan met
    // "<naam> klaar vóór". We zoeken 'm op via de friendly_name, want de
    // exacte entity_id kan per HA-installatie iets verschillen.
    const naamKort = naam.trim().toLowerCase();
    let deadlineEntity = null;
    for (const id of Object.keys(this.hass.states)) {
      if (!id.startsWith("time.")) continue;
      const fn = (this.hass.states[id].attributes.friendly_name || "").toLowerCase();
      if (fn.includes(naamKort) && fn.includes("klaar")) {
        deadlineEntity = id;
        break;
      }
    }
    const deadlineState = deadlineEntity ? this.hass.states[deadlineEntity] : null;
    let deadlineTijd = "";
    if (deadlineState && deadlineState.state) {
      deadlineTijd = deadlineState.state.slice(0, 5); // 'HH:MM'
    } else if (a.deadline) {
      deadlineTijd = a.deadline;
    }
    const heeftDeadline = !!deadlineState;

    return html`
      <div
        class="row ${draait ? "active" : "idle"} ${magZoeken === false ? "paused" : ""}"
        style="--c:${meta.color};--g:${meta.glow}"
      >
        <div class="badge" @click=${() => this._openMore(entityId)}>
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path
              d="${meta.icon}"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
        </div>

        <div class="body" @click=${() => this._openMore(entityId)}>
          <div class="line1">
            <span class="name">${naam}</span>
            <span class="state">${magZoeken === false ? "Gepauzeerd" : meta.label}</span>
          </div>
          <div class="line2">
            ${a.toelichting || (draait ? "draait" : "staat uit")}
          </div>
          ${heeftDeadline
            ? html`<div class="deadline">
                <svg viewBox="0 0 24 24" class="klok" aria-hidden="true">
                  <path d="M12 8v5l3 2M12 3a9 9 0 100 18 9 9 0 000-18z"
                    fill="none" stroke="currentColor" stroke-width="2"
                    stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
                <span>klaar vóór</span>
                <input
                  type="time"
                  class="tijd"
                  .value=${deadlineTijd}
                  @change=${(e) => this._setDeadline(deadlineEntity, e.target.value)}
                  @click=${(e) => e.stopPropagation()}
                />
              </div>`
            : ""}
          ${amps && magZoeken !== false
            ? html`<div class="bar">
                <div class="fill" style="width:${ampPct}%"></div>
                <span class="amps">${amps} A · ${(watt / 1000).toFixed(1)} kW</span>
              </div>`
            : ""}
        </div>

        <div class="right">
          ${magZoeken !== null
            ? html`<button
                class="zoek ${magZoeken ? "aan" : "uit"}"
                @click=${() => this._toggleZoek(zoekId)}
                title="${magZoeken ? "Mag zoeken — tik om te pauzeren" : "Gepauzeerd — tik om te activeren"}"
              >
                ${magZoeken ? "Aan" : "Uit"}
              </button>`
            : ""}
          ${uren > 0
            ? html`<span class="need">${Number(uren).toFixed(1)} u</span>`
            : html`<span class="need done">✓</span>`}
        </div>
      </div>
    `;
  }

  _toggleZoek(entity) {
    this.hass.callService("switch", "toggle", { entity_id: entity });
  }

  _setDeadline(timeEntity, tijd) {
    // tijd is 'HH:MM'. De time-entiteit verwacht 'HH:MM:SS'.
    if (!tijd) return;
    const waarde = tijd.length === 5 ? `${tijd}:00` : tijd;
    this.hass.callService("time", "set_value", {
      entity_id: timeEntity,
      time: waarde,
    });
  }

  // --- Advies: bouw een uurlijkse reeks met prijs, zon en aanbeveling ----
  _buildForecast() {
    const uren = [];
    const prices = this._priceList();
    if (!prices || !prices.length) return null;

    // Zon per uur (Wh), genormaliseerd uit Forecast.Solar of Solcast.
    const zon = this._hourlySolar();

    const n = Math.min(prices.length, 24);
    let goedkoopDrempel = null;
    // Drempel = gemiddelde van de zichtbare uren; onder = "goedkoop".
    const geldig = prices.slice(0, n).map(Number).filter((x) => !isNaN(x));
    if (geldig.length) {
      goedkoopDrempel =
        geldig.reduce((a, b) => a + b, 0) / geldig.length;
    }
    const maxZon = zon ? Math.max(1, ...Object.values(zon)) : 0;

    const nu = new Date();
    for (let i = 0; i < n; i++) {
      const prijs = Number(prices[i]);
      const uurDate = new Date(nu.getTime() + i * 3600000);
      const uur = uurDate.getHours();
      const zonWh = zon ? zon[this._hourKey(uurDate)] || 0 : 0;

      // Advies per uur: zon wint van goedkoop wint van neutraal.
      let advies = "neutraal";
      if (maxZon > 0 && zonWh >= maxZon * 0.35) advies = "zon";
      else if (goedkoopDrempel !== null && prijs <= goedkoopDrempel)
        advies = "goedkoop";

      uren.push({
        uur,
        prijs: isNaN(prijs) ? null : prijs,
        zon: zonWh,
        zonPct: maxZon ? zonWh / maxZon : 0,
        advies,
        isNu: i === 0,
      });
    }
    return uren;
  }

  // Normaliseer zon-forecast naar { "YYYY-MM-DDTHH": wattuur }.
  _hourlySolar() {
    const ent = this._forecastEntity();
    if (!ent || !this.hass.states[ent]) return null;
    const a = this.hass.states[ent].attributes;
    const out = {};

    // Solcast (jouw sensor): attribuut 'forecast' = lijst van
    // { period_end, pv_estimate (kW) } per half uur.
    const sc =
      a[this._forecastAttr()] ||
      a.detailed_forecast ||
      a.detailedHourly ||
      a.detailedForecast;
    if (Array.isArray(sc)) {
      for (const item of sc) {
        const stamp = item.period_end || item.period_start;
        const d = new Date(stamp);
        if (isNaN(d)) continue;
        // kW over een half uur -> Wh: kW * 1000 * 0.5.
        const wh = Number(item.pv_estimate) * 1000 * 0.5;
        out[this._hourKey(d)] = (out[this._hourKey(d)] || 0) + wh;
      }
      return out;
    }

    // Forecast.Solar-terugval: 'watt_hours' als object.
    const fs = a.watt_hours || a.watt_hours_period;
    if (fs && typeof fs === "object") {
      for (const [k, v] of Object.entries(fs)) {
        const d = new Date(k.replace(" ", "T"));
        if (!isNaN(d)) out[this._hourKey(d)] = (out[this._hourKey(d)] || 0) + Number(v);
      }
      return out;
    }
    return null;
  }

  _hourKey(d) {
    return `${d.getFullYear()}-${d.getMonth()}-${d.getDate()}T${d.getHours()}`;
  }

  _adviceGraph() {
    const uren = this._buildForecast();
    if (!uren) return "";

    const kleuren = {
      zon: "#E8A33D",
      goedkoop: "#3FA7A0",
      neutraal: "var(--divider-color, rgba(0,0,0,0.12))",
    };

    return html`
      <div class="advies">
        <div class="advies-kop">
          <span>Beste momenten — komende ${uren.length} uur</span>
          <span class="legenda">
            <i style="background:#E8A33D"></i>zon
            <i style="background:#3FA7A0"></i>goedkoop
          </span>
        </div>
        <div class="balken">
          ${uren.map(
            (u) => html`
              <div class="balk-wrap ${u.isNu ? "nu" : ""}" title="${u.uur}:00 — ${u.prijs !== null ? u.prijs.toFixed(3) + " €/kWh" : "?"}${u.zon ? ", " + Math.round(u.zon) + " Wh zon" : ""}">
                <div class="balk-col">
                  ${u.zonPct > 0
                    ? html`<div class="zon-cap" style="height:${Math.round(u.zonPct * 26)}px"></div>`
                    : ""}
                  <div
                    class="balk"
                    style="height:${this._priceHeight(u, uren)}px;background:${kleuren[u.advies]}"
                  ></div>
                </div>
                <span class="tick">${u.uur}</span>
              </div>
            `
          )}
        </div>
        <div class="advies-voet">Balkhoogte = prijs · arcering = verwachte zon</div>
      </div>
    `;
  }

  // Hoogte van het prijsbalkje: hoger = duurder (dus minder aantrekkelijk).
  // We draaien het om zodat goedkoop hoog oogt? Nee — houd prijs = hoogte,
  // want de kleur draagt het advies. Consistent en eerlijk.
  _priceHeight(u, uren) {
    const prijzen = uren.map((x) => x.prijs).filter((x) => x !== null);
    if (!prijzen.length || u.prijs === null) return 6;
    const min = Math.min(...prijzen);
    const max = Math.max(...prijzen);
    if (max === min) return 20;
    // 8..34 px, goedkoop = laag balkje, duur = hoog balkje.
    return 8 + ((u.prijs - min) / (max - min)) * 26;
  }

  static get styles() {
    return css`
      ha-card {
        padding: 0;
        overflow: hidden;
      }
      .head {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 16px 18px 12px;
      }
      .title {
        display: flex;
        align-items: center;
        gap: 10px;
        font-size: 1.05rem;
        font-weight: 600;
        letter-spacing: 0.01em;
      }
      .dot {
        width: 9px;
        height: 9px;
        border-radius: 50%;
        flex: none;
      }
      .dot.on {
        background: #5daE7e;
        box-shadow: 0 0 0 4px rgba(93, 174, 126, 0.18);
      }
      .dot.off {
        background: #7c8aa0;
        box-shadow: 0 0 0 4px rgba(124, 138, 160, 0.15);
      }
      .master {
        border: none;
        border-radius: 999px;
        padding: 6px 14px;
        font-size: 0.8rem;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.15s ease;
      }
      .master.on {
        background: rgba(93, 174, 126, 0.15);
        color: #5daE7e;
      }
      .master.off {
        background: rgba(124, 138, 160, 0.15);
        color: #7c8aa0;
      }
      .master:hover {
        filter: brightness(1.1);
      }
      .empty {
        padding: 8px 18px 20px;
        color: var(--secondary-text-color);
        font-size: 0.9rem;
        line-height: 1.5;
      }
      .row {
        display: flex;
        align-items: center;
        gap: 14px;
        padding: 12px 18px;
        cursor: pointer;
        border-top: 1px solid var(--divider-color, rgba(0, 0, 0, 0.08));
        transition: background 0.15s ease;
      }
      .row:hover {
        background: rgba(127, 127, 127, 0.05);
      }
      .row.idle {
        opacity: 0.72;
      }
      .badge {
        width: 40px;
        height: 40px;
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        flex: none;
        color: var(--c);
        background: color-mix(in srgb, var(--c) 14%, transparent);
      }
      .row.active .badge {
        color: #fff;
        background: var(--c);
        box-shadow: 0 0 18px -2px var(--g);
      }
      .badge svg {
        width: 22px;
        height: 22px;
      }
      .body {
        flex: 1;
        min-width: 0;
      }
      .line1 {
        display: flex;
        align-items: baseline;
        gap: 8px;
      }
      .name {
        font-weight: 600;
        font-size: 0.98rem;
      }
      .state {
        font-size: 0.78rem;
        font-weight: 600;
        color: var(--c);
      }
      .line2 {
        font-size: 0.8rem;
        color: var(--secondary-text-color);
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        margin-top: 2px;
      }
      .deadline {
        display: flex;
        align-items: center;
        gap: 5px;
        margin-top: 6px;
        font-size: 0.75rem;
        color: var(--secondary-text-color);
      }
      .deadline .klok {
        width: 14px;
        height: 14px;
        flex: none;
        opacity: 0.7;
      }
      .tijd {
        border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.15));
        border-radius: 7px;
        background: transparent;
        color: var(--primary-text-color);
        font-size: 0.78rem;
        font-weight: 600;
        padding: 2px 6px;
        font-family: inherit;
        cursor: pointer;
      }
      .tijd::-webkit-calendar-picker-indicator {
        cursor: pointer;
        opacity: 0.6;
      }
      .bar {
        position: relative;
        height: 16px;
        margin-top: 7px;
        border-radius: 8px;
        background: color-mix(in srgb, var(--c) 12%, transparent);
        overflow: hidden;
      }
      .fill {
        position: absolute;
        inset: 0 auto 0 0;
        background: linear-gradient(90deg, var(--c), var(--g));
        border-radius: 8px;
        transition: width 0.4s ease;
      }
      .amps {
        position: absolute;
        inset: 0;
        display: flex;
        align-items: center;
        padding-left: 8px;
        font-size: 0.68rem;
        font-weight: 700;
        color: #1f2937;
        text-shadow: 0 1px 2px rgba(255, 255, 255, 0.55);
      }
      .right {
        flex: none;
        text-align: right;
        display: flex;
        flex-direction: column;
        align-items: flex-end;
        gap: 4px;
      }
      .zoek {
        border: none;
        border-radius: 999px;
        padding: 3px 10px;
        font-size: 0.7rem;
        font-weight: 700;
        cursor: pointer;
        transition: all 0.15s ease;
      }
      .zoek.aan {
        background: color-mix(in srgb, var(--c) 20%, transparent);
        color: var(--c);
      }
      .zoek.uit {
        background: rgba(124, 138, 160, 0.18);
        color: #7c8aa0;
      }
      .zoek:hover {
        filter: brightness(1.08);
      }
      .row.paused {
        opacity: 0.5;
      }
      .row.paused .badge {
        color: #7c8aa0;
        background: rgba(124, 138, 160, 0.14);
        box-shadow: none;
      }
      .need {
        font-size: 0.85rem;
        font-weight: 600;
        color: var(--primary-text-color);
      }
      .need.done {
        color: #5daE7e;
        font-size: 1rem;
      }
      .row.missing {
        color: var(--error-color, #d06b62);
        font-size: 0.85rem;
      }
      .advies {
        padding: 14px 18px 16px;
        border-top: 1px solid var(--divider-color, rgba(0, 0, 0, 0.08));
      }
      .advies-kop {
        display: flex;
        align-items: center;
        justify-content: space-between;
        font-size: 0.78rem;
        color: var(--secondary-text-color);
        margin-bottom: 10px;
      }
      .legenda {
        display: flex;
        align-items: center;
        gap: 6px;
      }
      .legenda i {
        width: 9px;
        height: 9px;
        border-radius: 2px;
        display: inline-block;
        margin-left: 4px;
      }
      .balken {
        display: flex;
        align-items: flex-end;
        gap: 3px;
        height: 76px;
      }
      .balk-wrap {
        flex: 1;
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 4px;
        min-width: 0;
      }
      .balk-col {
        display: flex;
        flex-direction: column;
        justify-content: flex-end;
        align-items: center;
        height: 60px;
        width: 100%;
      }
      .zon-cap {
        width: 70%;
        max-width: 14px;
        background: repeating-linear-gradient(
          -45deg,
          #f6c979,
          #f6c979 2px,
          transparent 2px,
          transparent 4px
        );
        border-radius: 2px 2px 0 0;
        margin-bottom: 1px;
      }
      .balk {
        width: 100%;
        max-width: 16px;
        border-radius: 3px;
        transition: height 0.3s ease;
      }
      .balk-wrap.nu .balk {
        outline: 2px solid var(--primary-text-color);
        outline-offset: 1px;
      }
      .tick {
        font-size: 0.6rem;
        color: var(--secondary-text-color);
        line-height: 1;
      }
      .balk-wrap.nu .tick {
        font-weight: 700;
        color: var(--primary-text-color);
      }
      .advies-voet {
        margin-top: 8px;
        font-size: 0.66rem;
        color: var(--secondary-text-color);
        text-align: center;
        opacity: 0.85;
      }
      @media (prefers-reduced-motion: reduce) {
        .fill,
        .master,
        .balk {
          transition: none;
        }
      }
    `;
  }
}

customElements.define("slim-laden-card", SlimLadenCard);

// Zorg dat de kaart in de kaartkiezer verschijnt.
window.customCards = window.customCards || [];
window.customCards.push({
  type: "slim-laden-card",
  name: "Slim Laden",
  description: "Toont per apparaat de energiebron, laadstroom en status.",
  preview: true,
});
