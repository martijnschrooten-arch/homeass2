# Slim Laden

Een Home Assistant-integratie die je apparaten automatisch aanstuurt op het slimste moment: eerst je eigen zonne-energie, dan de goedkoopste uren van het net, en altijd op tijd klaar. Voor elektrische auto's, wasmachines, drogers, vaatwassers en andere stuurbare apparaten.

Wat geen enkele kant-en-klare tool precies zo doet: het combineert zon-overschot, dynamische prijzen én een deadline per apparaat, met prioriteit en bewaking van je aansluiting.

---

## Inhoud

- [Wat het doet](#wat-het-doet)
- [Wat het niet doet](#wat-het-niet-doet)
- [Installeren](#installeren)
- [Algemene instellingen](#algemene-instellingen)
- [Apparaten instellen](#apparaten-instellen)
- [De dashboardkaart](#de-dashboardkaart)
- [Hoe de beslissing werkt](#hoe-de-beslissing-werkt)
- [Per apparaat aan- en uitzetten](#per-apparaat-aan--en-uitzetten)
- [Deadlines per keer instellen](#deadlines-per-keer-instellen)
- [Startmethodes: switch en select](#startmethodes-switch-en-select)
- [Voorwaarden: afstandsbediening](#voorwaarden-afstandsbediening)
- [Problemen oplossen](#problemen-oplossen)
- [Licentie](#licentie)

---

## Wat het doet

**Sturing**

- Schakelt apparaten op het beste moment, in deze volgorde: eerst eigen zon-overschot, dan het goedkoopste net-uur, dan pas duurder als het moet.
- Verdeelt beperkte stroom op prioriteit: het belangrijkste apparaat krijgt eerst zon en aansluitruimte.
- Bewaakt je aansluitwaarde en laat apparaten wachten in plaats van je hoofdzekering te overbelasten.

**Voor een elektrische auto**

- Rekent uit hoeveel laden nodig is op basis van het werkelijke accupercentage.
- Moduleert de laadstroom mee met de beschikbare zon (bijvoorbeeld 9A bij weinig overschot, 16A 's nachts op vol vermogen).
- Laadt alleen als de auto is aangesloten en nog niet vol is.

**Deadlines**

- Zorgt dat elk apparaat op tijd klaar is (standaard 07:00).
- Deadline per keer instelbaar met een schuifje op je dashboard.
- Als de tijd dringt, draait het door — ook al is de stroom op dat moment duur.

**Bediening**

- Hoofdschakelaar om alles te pauzeren; jij neemt dan handmatig over.
- Per apparaat een aparte "mag zoeken"-knop.
- Per apparaat instelbaar of die knop na afloop vanzelf uit springt (eenmalig) of aan blijft (doorlopend).

**Veiligheid en voorwaarden**

- Start witgoed alleen als de afstandsbediening aan staat.
- Onderbreekt draaiende programma's niet.
- Ondersteunt zowel een gewone schakelaar als een start-commando via een select-entiteit.

**Op je dashboard**

- Een kaart die per apparaat toont wat het doet en waarom (zon, goedkoop, wachten, klaar).
- Een advies-grafiek met balkjes per uur, waar de beste momenten gekleurd zijn voor de komende 24 uur.

---

## Wat het niet doet

Eerlijk over de grenzen:

- Geen vooruit-plannende optimalisatie zoals EMHASS. Het beslist per moment, niet met een dagvooruitblik. Voor de meeste huishoudens is dat ruim voldoende; voor het uitknijpen van de laatste procenten is EMHASS sterker.
- Het lost het onderbrekingsprobleem van witgoed niet magisch op. Zet een wasmachine op niet-onderbreekbaar, dan start Slim Laden hem op het juiste moment en laat hem daarna met rust. Gebruik bij voorkeur de uitgestelde start of afstandsbediening van het apparaat zelf als terugval.

---

## Installeren

### Via HACS (aanbevolen)

1. Zet deze repository op GitHub (public).
2. In Home Assistant: HACS, rechtsboven de drie puntjes, **Aangepaste repositories**.
3. Plak de URL van je repository, categorie **Integratie**.
4. Zoek **Slim Laden**, download, en herstart Home Assistant.
5. Ga naar Instellingen, Apparaten en diensten, **Integratie toevoegen**, en zoek Slim Laden.

De dashboardkaart wordt door HACS als aparte bron geregistreerd.

### Handmatig (zonder HACS)

1. Kopieer de map `custom_components/slim_laden` naar de `custom_components`-map van je Home Assistant (naast `configuration.yaml`).
2. Kopieer `www/slim-laden-card.js` naar de `www`-map van je Home Assistant.
3. Herstart Home Assistant.
4. Voeg de integratie toe via Instellingen, Apparaten en diensten.
5. Registreer de kaart: Instellingen, Dashboards, drie puntjes, Bronnen, Toevoegen. URL `/local/slim-laden-card.js`, type JavaScript-module.

> **Belangrijk:** de mapstructuur moet exact `custom_components/slim_laden/manifest.json` zijn. Eén map te diep of de bestanden los in `custom_components` en Home Assistant ziet de integratie niet.

---

## Algemene instellingen

Bij de eerste installatie zijn de velden al ingevuld met logische standaardwaarden. Controleer ze.

| Veld | Betekenis |
|------|-----------|
| Netvermogen-sensor | Je P1-meter in Watt. Positief = afname van het net, negatief = teruglevering. |
| Meter omgekeerd | Aanvinken als jouw meter het andersom doet (+ bij teruglevering). |
| Prijs-sensor | Een sensor met een attribuut dat de uurprijzen als lijst bevat. |
| Prijs-attribuut | De naam van dat attribuut, vaak `prices`. |
| Aansluitgrens | In Watt. 3x20A is ongeveer 13800, 3x25A ongeveer 17250. |
| Herbereken-interval | Om de hoeveel seconden opnieuw wordt beslist (standaard 30). |

> De prijs-sensor moet **all-in prijzen** leveren, inclusief energiebelasting, opslag en btw — niet de kale beursprijs. Anders schuift het systeem voor te weinig winst.

---

## Apparaten instellen

Elk apparaat heeft een set velden. De belangrijkste:

| Veld | Betekenis |
|------|-----------|
| Naam | Bijvoorbeeld Auto, Wasmachine. |
| Startmethode | `switch` (aan/uit) of `select` (optie kiezen, zoals `run`). |
| Schakelaar | De switch-entiteit (bij methode switch). |
| Select-entiteit + optie | De select en de optie om te starten (bij methode select). |
| Verbruik (W) | Het vermogen wanneer het apparaat aan staat. |
| Prioriteit | 1 is het belangrijkst; krijgt eerst stroom en ruimte. |
| Deadline | Klaar voor dit tijdstip (uu:mm). Leeg = geen deadline. |
| Deadline-helper | Optioneel: een tijd-helper die de deadline per keer overrulet. |
| Draaiuren | Benodigde uren per dag (voor apparaten zonder accu). |
| Onderbreekbaar | Mag de stroom eraf en weer aan? Auto: ja. Witgoed: nee. |
| Auto-reset | Zoek-knop springt uit als klaar (eenmalig). Auto: uit laten. |
| Afstandsbediening | Binary_sensor die aan moet staan om te mogen starten. |
| Accu-sensor + capaciteit | Voor een auto: het accupercentage en de capaciteit in kWh. |
| Laadstroom-entiteit | Voor regelbaar laden: de number-entiteit in ampère. |

### Voorbeeld: een elektrische auto

| Veld | Waarde |
|------|--------|
| Startmethode | switch |
| Schakelaar | `switch.laadpaal_opladen` |
| Verbruik | 11040 |
| Prioriteit | 1 |
| Deadline | 07:00 |
| Onderbreekbaar | ja |
| Klaar-sensor + statussen | `sensor.laadpaal_modus`, `Wachten,Opladen` |
| Accu-sensor + capaciteit | `sensor.auto_accu`, 78 |
| Laadstroom-entiteit | `number.laadpaal_stroom`, 6-16A, 3 fasen |
| Zon meepakken | aan |

### Voorbeeld: een wasmachine (via select)

| Veld | Waarde |
|------|--------|
| Startmethode | select |
| Select-entiteit + optie | `select.wasmachine`, `run` |
| Draai-sensor + statussen | `sensor.wasmachine_machinestatus`, `Run,running` |
| Verbruik | 2000 |
| Prioriteit | 2 |
| Deadline | 07:00 |
| Onderbreekbaar | nee |
| Auto-reset | aan |
| Afstandsbediening | `binary_sensor.wasmachine_afstandsbediening` |

---

## De dashboardkaart

Voeg de kaart toe via de kaartkiezer (zoek "Slim Laden") of met:

```yaml
type: custom:slim-laden-card
```

Meer is niet nodig; de kaart vindt zelf je apparaten en de hoofdschakelaar. Opties:

```yaml
type: custom:slim-laden-card
master: switch.slim_laden_actief
price_entity: sensor.energieprijzen_reeks
price_attribute: prices
forecast_entity: sensor.energy_production_today
devices:
  - sensor.auto_status
  - sensor.wasmachine_status
```

Per rij zie je het icoon en de kleur van de energiebron, de naam en status, de toelichting (waarom), voor de auto een laadstroom-balk, en rechts de resterende uren plus de aan/uit-knop.

### De advies-grafiek

Onderaan verschijnt een balkje per uur voor de komende 24 uur:

- **Kleur** = het advies: amber als er zon verwacht wordt, teal bij een goedkoop uur, grijs als het geen aanrader is.
- **Hoogte** = de prijs van dat uur.
- **Arcering bovenop** = de verwachte zonproductie.
- Het huidige uur heeft een omlijning.

Voor het amber zon-advies heb je een uurlijkse PV-forecast nodig. Het simpelst is de **Forecast.Solar** integratie (in Home Assistant, gratis). Wijs de sensor aan met `forecast_entity`. Zonder forecast toont de grafiek alleen het prijs-advies.

---

## Hoe de beslissing werkt

Elke ronde, per apparaat op prioriteitsvolgorde:

1. Bereken hoeveel het nog moet draaien (accutekort of resterende draaiuren).
2. Klaar, staat niet klaar, of afstandsbediening uit? Niets doen.
3. Past niet binnen de aansluiting? Wachten.
4. Regelbaar apparaat met zon-voorkeur: pak zoveel van het overschot als er is en moduleer de laadstroom mee. Zakt de zon onder het minimum, dan alleen draaien als het ook goedkoop is of de deadline dwingt.
5. Vast apparaat: draait het (bijna) volledig op zon? Aan.
6. Deadline bijna onhaalbaar? Aan, ongeacht de prijs.
7. Dit uur bij de goedkoopste en onder het gemiddelde? Aan.
8. Anders: wachten.

Het overschot en de aansluitruimte worden op prioriteit verdeeld. Zo lekt er niets naar het net zolang een hoger geprioriteerd apparaat het kan gebruiken, en gaat niets over de aansluitgrens.

---

## Per apparaat aan- en uitzetten

Elk apparaat heeft een eigen "mag zoeken"-schakelaar (`switch.<naam>_mag_zoeken`) en een knop in de kaart. Staat hij aan, dan doet het apparaat mee in de planning. Staat hij uit, dan wordt het apparaat volledig genegeerd en toont de kaart "gepauzeerd".

Je bepaalt zelf welke apparaten meedoen; Slim Laden bepaalt zelf de volgorde en het moment, op basis van de prioriteit. Je hoeft dus nooit handmatig te kiezen wat eerst moet.

Met **auto-reset** springt de knop na afloop vanzelf uit. Handig voor witgoed: je zet de knop aan als er een was klaarstaat, het systeem draait hem op het beste moment, en daarna gaat de knop uit zodat hij niet ongevraagd opnieuw start. Voor een auto laat je auto-reset uit, zodat die elke nacht doorlopend slim laadt.

---

## Deadlines per keer instellen

Standaard heeft elk apparaat een vaste deadline. Wil je die per keer zelf kiezen, gebruik dan een tijd-helper.

1. Maak per apparaat een helper: Instellingen, Apparaten en diensten, Helpers, Helper aanmaken, **Datum en/of tijd**, kies "Alleen tijd".
2. Wijs die helper bij het apparaat aan in het veld "Deadline-helper".
3. Zet de helper op je dashboard.

Staat de helper op een geldige tijd, dan gebruikt Slim Laden die in plaats van de vaste deadline. Is de helper leeg of onbeschikbaar, dan valt het terug op de vaste tijd.

---

## Startmethodes: switch en select

Niet elk apparaat gaat aan via een simpele schakelaar.

- **switch** — een gewone aan/uit-schakelaar. `switch.turn_on` en `switch.turn_off`.
- **select** — het apparaat wordt gestart door een select-entiteit op een optie te zetten, zoals `select.wasmachine` naar `run`. Dit is een start-commando, geen aan/uit: het wordt eenmalig gestuurd.

Bij de select-methode is een **draai-sensor** essentieel. Slim Laden leest die om te weten of het apparaat al loopt, zodat het start-commando niet elke ronde opnieuw wordt gestuurd.

> Controleer de statuswaarden van je draai-sensor in Ontwikkelhulpmiddelen, Statussen. Vul bij "draai-statussen" precies de waarde in die de sensor toont wanneer het apparaat draait. Klopt dit niet, dan denkt Slim Laden dat het apparaat nooit draait en blijft het het start-commando herhalen.

Omdat een select op `run` niet teruggedraaid kan worden zonder het programma af te breken, zijn select-apparaten altijd niet-onderbreekbaar.

---

## Voorwaarden: afstandsbediening

Veel wasmachines en drogers starten alleen op afstand als een "afstandsbediening"-stand aan staat. Per apparaat kun je een binary_sensor opgeven die **on** moet zijn, anders wordt het apparaat overgeslagen met de melding "afstandsbediening staat uit".

Als die sensor onbekend of onbeschikbaar is, behandelt Slim Laden dat als "uit" — veiliger, want dan start het niet per ongeluk terwijl het apparaat niet klaarstaat.

---

## Problemen oplossen

**De integratie verschijnt niet na installatie.** Controleer de mapstructuur: het moet `custom_components/slim_laden/manifest.json` zijn, niet een map dieper.

**Een apparaat draait op een duur moment.** Controleer of je prijs-sensor all-in prijzen levert en niet de kale beursprijs. Kijk ook of het attribuut klopt (vaak `prices`).

**Het teken van de P1-meter klopt niet.** Kijk 's middags met zon op het dak naar de netvermogen-sensor. Die hoort dan negatief te zijn. Is hij positief, vink dan "Meter omgekeerd" aan.

**De auto haalt zijn deadline niet.** Bij een lege accu en een korte nacht kan het laadvermogen te laag zijn om op tijd vol te zijn. Sluit eerder aan, verlaag het laaddoel, of controleer of het ingestelde laadvermogen klopt.

**Een select-apparaat blijft opnieuw starten.** De draai-statussen kloppen niet. Kijk wat de machinestatus-sensor toont als het apparaat loopt en vul die waarde in.

**Een apparaat komt nooit aan de beurt.** Waarschijnlijk vult een hoger geprioriteerd apparaat de aansluiting. Verlaag het vermogen van dat apparaat, of geef het wachtende apparaat een hogere prioriteit.

**Er schakelt niets terwijl ik verwacht dat het wel moet.** Controleer of de hoofdschakelaar aan staat, of de "mag zoeken"-knop van dat apparaat aan staat, en of een eventuele afstandsbediening aan staat.

### Meekijken met logging

Wil je precies zien waarom Slim Laden een keuze maakt, zet dan debug-logging aan. Voeg dit toe aan `configuration.yaml` en herstart:

```yaml
logger:
  logs:
    custom_components.slim_laden: debug
```

In de logboeken (Instellingen, Systeem, Logboeken) verschijnt dan elke ronde een regel met het overschot en de beslissing per apparaat, bijvoorbeeld: `overschot=6000W actief=True | Auto=AAN(zon), Wasmachine=uit(wachten)`. Starten en stoppen van apparaten worden altijd gelogd, ook zonder debug. Ontbrekende of verkeerd geconfigureerde sensoren geven een waarschuwing.

---

## Aan de slag: veilige eerste keer

Zet na installatie de hoofdschakelaar `switch.slim_laden_actief` op **uit**. Dan rekent het systeem alles door en tonen de statussensoren en de grafiek wat het zou doen, maar er wordt niets geschakeld. Kijk een dag mee. Klopt alles, zet de schakelaar dan aan.

---

## Licentie

Vrij te gebruiken en aan te passen. Geen garantie. Test met de hoofdschakelaar uit voordat je het loslaat op je meterkast.
