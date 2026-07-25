# Slim Laden — dashboardkaart

Een custom Lovelace-kaart die per apparaat toont waar de stroom nu vandaan komt: zon (amber), goedkoop net (teal), wachten (grijs), klaar (groen). Bij de auto verschijnt een laadstroom-balk die meebeweegt met de ampère.

## Installeren

### Snelste manier (zonder HACS)

1. Kopieer `slim-laden-card.js` naar `/config/www/` in je Home Assistant.
2. Ga naar Instellingen → Dashboards → (rechtsboven de drie puntjes) → Bronnen.
3. Voeg toe: URL `/local/slim-laden-card.js`, type **JavaScript-module**.
4. Ververs je browser.

### Via HACS

Als je de integratie al via HACS als custom repository hebt toegevoegd, kun je de kaart als aparte plugin-repository toevoegen (categorie **Lovelace**). HACS registreert de bron dan automatisch.

## Op je dashboard zetten

Bewerk je dashboard → kaart toevoegen → zoek **Slim Laden** in de kiezer. Of plak handmatig:

```yaml
type: custom:slim-laden-card
```

Meer is niet nodig — de kaart vindt zelf alle `sensor.*_status` van de integratie en de hoofdschakelaar `switch.slim_laden_actief`.

## Opties (allemaal optioneel)

```yaml
type: custom:slim-laden-card
master: switch.slim_laden_actief      # hoofdschakelaar (dit is de standaard)
price_entity: sensor.energieprijzen_reeks   # prijs-sensor voor de grafiek
price_attribute: prices               # attribuut met de uurprijzen
forecast_entity: sensor.energy_production_today   # PV-forecast (optioneel)
devices:                              # expliciete volgorde/selectie
  - sensor.auto_status
  - sensor.wasmachine_status
  - sensor.droger_status
```

Laat je `devices` weg, dan toont de kaart automatisch alle statussensoren die de integratie heeft aangemaakt.

## De advies-grafiek

Onderaan verschijnt een balkje per uur voor de komende 24 uur:

- **Kleur** = het advies: amber als er dan zon verwacht wordt, teal als het een goedkoop uur is (onder het gemiddelde), grijs als het geen aanrader is.
- **Hoogte** = de prijs van dat uur (hoog = duur).
- **Arcering bovenop** = de verwachte zonproductie dat uur.
- Het huidige uur heeft een omlijning.

Zo zie je in één oogopslag wanneer je apparaten waarschijnlijk gaan draaien en waarom.

### Zonprognose toevoegen (voor het amber-advies)

De prijzen heb je al. Voor het zon-deel heb je een uurlijkse PV-forecast nodig. Het simpelst voor Enphase: de **Forecast.Solar** integratie (zit in HA, gratis, geen sleutel). Na installatie wijs je in de kaart de sensor aan met `forecast_entity`, bijvoorbeeld `sensor.energy_production_today`.

De kaart snapt zowel Forecast.Solar (`watt_hours` attribuut) als Solcast (`detailedHourly`/`detailedForecast`). Laat je `forecast_entity` weg, dan toont de grafiek alleen het prijs-advies en werkt de rest gewoon.

## Wat je ziet per rij

- **Icoon + kleur**: de energiebron van dit moment
- **Naam + status-label**: bijv. "Auto — Op zon"
- **Toelichting**: de reden uit de integratie ("9A op zon", "nog 4.0 u tot deadline")
- **Laadbalk** (alleen regelbare apparaten): de actuele laadstroom in A en kW
- **Rechts**: resterende uren, of ✓ als het klaar is

Tik op een rij voor de volledige entiteitsdetails. Tik op de knop rechtsboven om Slim Laden te pauzeren (dan neem jij de controle over).
```
