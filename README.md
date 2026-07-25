# Slim Laden

Een Home Assistant-integratie die je apparaten automatisch aanstuurt op basis van, in deze volgorde:

1. **Eigen zon-overschot** — draait het apparaat als er genoeg teruglevering is (gratis stroom)
2. **Goedkoopste net-uur** — geen zon? Dan draaien op de goedkoopste resterende uren vóór de deadline
3. **Deadline** — moet het apparaat op tijd klaar zijn en is er geen goedkoper moment meer? Dan draaien, ongeacht de prijs

Alles begrensd door je **aansluitwaarde**, waarbij hoger geprioriteerde apparaten eerst stroom en ruimte krijgen.

Dit is het idee waar geen kant-en-klare tool precies in voorziet: AURUM doet alleen zon, AIO doet alleen prijs. Slim Laden combineert beide met een **deadline per apparaat**.

## Wat het NIET doet

Eerlijk over de grenzen:

- Geen vooruit-plannende optimalisatie zoals EMHASS. Het beslist per moment, niet met een dagvooruitblik. Voor de meeste huishoudens is dat ruim voldoende; voor het uitknijpen van de laatste procenten is EMHASS sterker.
- Het lost het onderbrekingsprobleem van witgoed niet magisch op. Zet een wasmachine op `onderbreekbaar = nee`, dan schakelt Slim Laden hem aan op het juiste moment en laat hem daarna met rust. Maar gebruik bij voorkeur de uitgestelde-start van het apparaat zelf als terugval.

## Installatie

1. HACS → rechtsboven de drie puntjes → **Aangepaste repositories**
2. Voeg je repository-URL toe, categorie **Integratie**
3. Zoek **Slim Laden**, download, herstart Home Assistant
4. Instellingen → Apparaten en diensten → **Integratie toevoegen** → Slim Laden

## Instellen

Bij de eerste installatie zijn de velden **al ingevuld met de waarden uit ons gesprek**. Je doorloopt drie korte schermen:

1. **Algemene instellingen** — al ingevuld met `sensor.p1_meter_power`, `sensor.energieprijzen_reeks` en 13800 W aansluiting. Controleer en bevestig.
2. **Apparaten vooraf invullen?** — laat aangevinkt om Auto, Wasmachine en Droger meteen aan te maken.
3. Klaar.

Daarna hoef je nog maar één ding te doen: bij Wasmachine en Droger staat de schakelaar op `switch.WIJZIG_MIJ_...`. Ga naar Instellingen → Apparaten en diensten → Slim Laden → Configureren → Apparaat toevoegen, of pas de bestaande aan zodra je de echte switch-entiteit van je slimme stekkers weet.

### Wat er vooraf is ingevuld

**Auto** (compleet, niets te wijzigen):

| Veld | Waarde |
|---|---|
| Schakelaar | `switch.gpn040115_opladen` |
| Verbruik | 11040 W |
| Prioriteit | 1 |
| Deadline | 07:00 |
| Klaar-sensor | `sensor.gpn040115_opladermodus` |
| Klaar-statussen | Wachten, Opladen |
| Accu-sensor | `sensor.volvo_xc40_batterij` |
| Accucapaciteit | 78 kWh |

**Wasmachine** (prioriteit 2, 2000 W, 2 draaiuren, niet-onderbreekbaar) en **Droger** (prioriteit 3, 2500 W) — beide met deadline 07:00. Vul alleen de echte schakelaar nog in.

### Waarden die je zelf nog moet checken

- **Laadvermogen auto (11040 W)** — controleer via het middagplateau van `sensor.gpn040115_laadvermogen`. Blijkt het 7400, pas het aan.
- **Wasmachine/droger vermogen** — 2000 en 2500 W zijn schattingen; kijk op je slimme stekker wat ze werkelijk trekken.
- **Deadlines** — allemaal 07:00 als aanname.

## Entiteiten die je krijgt

| Entiteit | Betekenis |
|---|---|
| `switch.slim_laden_actief` | Hoofdschakelaar. Uit = jij hebt handmatige controle |
| `sensor.<apparaat>_status` | Toont de huidige beslissing: `zon`, `goedkoop_net`, `deadline_nadert`, `wachten`, `klaar`, `aansluiting_vol` |

De statussensor heeft attributen `moet_draaien`, `uren_nodig` en `toelichting` zodat je precies ziet waaróm.

## Belangrijk voor jouw situatie

De prijs-sensor moet **all-in prijzen** leveren (inclusief belasting, opslag en btw), niet de kale beursprijs — anders schuift het systeem voor te weinig winst. De trigger-based template sensor uit je EMHASS-opzet levert precies dat; hergebruik die.

## Hoe de beslissing werkt (kort)

Elke ronde, per apparaat op prioriteitsvolgorde:

- Bereken hoeveel het nog moet draaien (accutekort of resterende draaiuren)
- Klaar of staat niet klaar? → niets doen
- **Regelbaar apparaat (laadpaal) met zon-voorkeur:** pak zoveel van het overschot als er is, moduleer de laadstroom mee (bijv. 6000 W zon → 9A). Zakt de zon onder het minimum (bijv. 6A), dan laadt hij alleen door als het óók een goedkoop net-uur is of de deadline dwingt — anders wacht hij.
- **Vast apparaat:** draait het (bijna) volledig op zon? → aan
- Deadline bijna onhaalbaar? → aan, ongeacht prijs
- Dit uur bij de goedkoopste én onder het gemiddelde? → aan (op vol vermogen)
- Anders → wachten

Het overschot wordt op prioriteit verdeeld: het belangrijkste apparaat krijgt eerst zon en aansluitruimte. Zo lekt er niets naar het net zolang een hoger geprioriteerd apparaat het kan gebruiken, en gaat niets over de aansluitgrens.

### Regelbaar laden (de auto)

De auto-preset staat op **regelbaar**: hij moduleert de laadstroom mee met de beschikbare zon in plaats van simpel aan/uit. Daarvoor gebruikt hij een `number`-entiteit voor de laadstroom in ampère.

De preset gaat uit van `number.gpn040115_laadstroom`, 6–16A, 3 fasen. **Controleer de naam** van die number-entiteit bij je laadpaal en pas 'm aan als hij anders heet. Klopt het minimum of maximum niet (sommige palen doen 6–32A), corrigeer dat ook.

Zet je `Zon meepakken` uit, dan gedraagt de auto zich weer als simpel aan/uit-apparaat op vol vermogen.

## Licentie

Vrij te gebruiken en aan te passen. Geen garantie — test met de hoofdschakelaar uit voordat je het loslaat op je meterkast.
