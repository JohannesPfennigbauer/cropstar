# Grundfolgen je Kultur

**Stand und Lesedatum: 22. Dezember 2026. Vom Betrieb bestätigt am 22.12.2026.** Die Daten liegen
in [`sequences.csv`](../../apps/api/src/cropstar_api/rotation_knowledge/sequences.csv), die
Zuordnung der AMA-Codes in
[`sequence_crops.csv`](../../apps/api/src/cropstar_api/rotation_knowledge/sequence_crops.csv).

Vorgabe wie bei den Kulturwerten: wenige, verlässliche Quellen, die viele Kulturen einheitlich
abdecken; kein Data-Picking.

## Quellen

| ID | Quelle | Wofür |
|---|---|---|
| `ble_as` | BLE, oekolandbau.de, [Bio-Anbausteckbriefe](https://www.oekolandbau.de/bio-in-der-praxis/oekologische-landwirtschaft/oekologischer-pflanzenbau/bio-anbausteckbriefe/) | Saat- und Erntefenster, Striegel- und Hackdurchgänge. Deutschland, nicht pannonisch. |
| `idb_ag` | [IDB Bio-Verfahren](https://idb.agrarforschung.at/verfahren/bio), Version 2.1.1 | Anzahl der Arbeitsgänge eines österreichischen Rechenbeispiels; keine Termine. |
| `praxis` | keine | Wo beide nichts nennen. Vom Betrieb bestätigt, keine Literaturquelle. |

Verworfen: eine inoffizielle Kopie einer BLE-Broschüre (Original nicht auffindbar).

## Regeln

- Vorschläge verwenden die **untere** Anzahl und kein Gerät. Die Wochen verteilen sich
  gleichmäßig über das Fenster.
- Untere Anzahl: 1, außer die Steckbriefe nennen mehr. Obere Anzahl: Steckbrief oder IDB.
- Monatsangaben der Quellen sind in ISO-Kalenderwochen umgerechnet ("Mitte April bis Mitte
  Mai" → KW 16–20). Diese Umrechnung ist unsere.
- Die Fenster für Bodenbearbeitung und Beikrautregulierung sind fast überall Praxisannahmen:
  die Steckbriefe nennen Wuchsstadien, keine Termine.
- Düngung ist nie Teil einer Grundfolge.

## Lücken

Keine Grundfolge (zu wenig belegt): Kleegras, Luzerne, Grünland, Hartweizen, Emmer, Einkorn,
Sommerroggen, Sommertriticale, Winterhafer, Wintererbse, Feldgemüse außer Ölkürbis. Solche
Kulturen bekommen Vorschläge nur aus der eigenen Vergangenheit des Betriebs.

Ölkürbis stützt sich auf den allgemeinen Kürbis-Steckbrief, Grünbrache allein auf das
IDB-Beispiel "Biodiversität".
