# Op GitHub zetten

Zo krijg je Slim Laden op GitHub, zodat je het via HACS kunt installeren. Je hoeft geen command line te gebruiken.

## 1. Maak een repository

1. Ga naar github.com en log in (of maak gratis een account).
2. Klik rechtsboven op **+** en dan **New repository**.
3. Naam: bijvoorbeeld `slim-laden`.
4. Zet op **Public** (HACS kan geen prive-repo lezen).
5. Vink **Add a README file** aan.
6. Klik **Create repository**.

## 2. Upload de bestanden

Gebruik NIET de import- of clone-functie. Upload de bestanden direct.

1. Pak `slim_laden.zip` uit op je computer.
2. Op je repo-pagina: klik **Add file** en dan **Upload files**.
3. Sleep de INHOUD van de uitgepakte map het vak in: de map `custom_components`, de map `www`, en de losse bestanden `hacs.json`, `README.md`, `INSTALL-GITHUB.md`.
4. Sleep dus niet de zip zelf en niet de buitenste map, maar wat erin zit.
5. Klik onderaan **Commit changes**.

Je repo ziet er dan zo uit:

```
custom_components/slim_laden/...
www/slim-laden-card.js
hacs.json
README.md
```

## 3. Zet je naam in het manifest

1. Klik in je repo op `custom_components`, dan `slim_laden`, dan `manifest.json`.
2. Klik op het potlood-icoon om te bewerken.
3. Vervang overal `JOUW_NAAM` door je echte GitHub-gebruikersnaam (drie plekken).
4. Klik **Commit changes**.

## 4. Voeg toe aan HACS

1. In Home Assistant: open HACS.
2. Rechtsboven de drie puntjes, dan **Aangepaste repositories**.
3. Plak de URL van je repo, bijvoorbeeld `https://github.com/jouwnaam/slim-laden`.
4. Categorie: **Integratie**.
5. Klik toevoegen. Slim Laden verschijnt nu in HACS; download het en herstart Home Assistant.

## Veelgemaakte fout

De melding "Could not resolve host" of "unable to access" betekent dat je de import/clone-functie gebruikte met een voorbeeld-URL. Sla die knop over. Met "Upload files" hoef je nooit een URL in te vullen.
