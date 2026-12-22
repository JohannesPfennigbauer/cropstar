# Kultur-Referenzwerte für Cropstar

**Stand und Lesedatum: 22. Dezember 2026.** Vorschläge zur Bestätigung, keine freigegebenen Betriebswerte. `–` bedeutet nicht belegt, nicht null.

Vorgaben des Betriebs für diese Recherche: höchstens 4–5 Quellen; nur Quellen, die viele Kulturen einheitlich abdecken; keine Einzelwerte aus Sonderquellen ("kein data-picking"). Anbaupausen der Kultur selbst stehen in [rotation-breaks-and-notes.md](rotation-breaks-and-notes.md).

## Quellenregister

| ID | Quelle | Version / Jahr | URL |
|---|---|---|---|
| NAPV | Nitrat-Aktionsprogramm-Verordnung, Republik Österreich | BGBl. II 495/2022 idF 277/2024; Anlage 3 Abschnitt III Tabelle 1 | [RIS, geltende Fassung](https://www.ris.bka.gv.at/GeltendeFassung.wxe?Abfrage=Bundesnormen&Gesetzesnummer=20012132) |
| IDB | Interaktive Deckungsbeiträge und Kalkulationsdaten, Bundesanstalt für Agrarwirtschaft und Bergbauernfragen | Anwendung 2.1.1 vom 09.12.2026; Betrachtungszeitraum 2020–2024 | [Bio-Verfahren](https://idb.agrarforschung.at/verfahren/bio) |
| LF25 | *Fruchtfolgegrundsätze im Ökologischen Landbau*, LfULG Sachsen | 2. Auflage, 2025; S. 10 | [PDF](https://publikationen.sachsen.de/bdb/artikel/41315/documents/71946) |

LF25 wurde hier anhand der vorhandenen Recherche [rotation-breaks-and-notes.md](rotation-breaks-and-notes.md) ausgewertet; das PDF wurde für diese Recherche nicht erneut gelesen.

## Vorschlagstabelle

IDB-Werte sind **Bio, 2020–2024, €/ha inklusive USt., Hauptproduktionsgebiet Nordöstliches Flach- und Hügelland** (auf Wunsch des Betriebs; am 22.12.2026 in IDB abgelesen und je Seite auf Gebiet und Zeitraum geprüft). Kartoffeln gibt es in IDB nur fürs Bundesgebiet. Die IDB-Auswahl steht jeweils beim Wert; der angegebene Ertrag ist die Vorbelegung in t/ha. Gemeinsame Einstellungen und Einschränkungen stehen unter der Tabelle.

| crop_key | Kultur | break_related: Jahre + verwandte Kulturen | n_effect_kg_ha | gross_margin_eur_ha: Bio, 2020–2024; Quelle und Auswahl |
|---|---|---|---|---|
| pea | Erbse | – | 20 – NAPV, Körnererbse | 266,42 – [IDB Körnererbsen](https://idb.agrarforschung.at/verfahren/bio/biokoernererbsen), 1,88 t/ha |
| faba_bean | Ackerbohne | – | 20 – NAPV, Ackerbohne | 90,79 – [IDB Ackerbohnen](https://idb.agrarforschung.at/verfahren/bio/bioackerbohnen), 1,56 t/ha |
| lupin | Lupine | – | – | – |
| soy | Sojabohne | – | 0 – NAPV, Sojabohne | 947,34 – [IDB Sojabohnen](https://idb.agrarforschung.at/verfahren/bio/biosojabohnen), 2,39 t/ha |
| lentil | Linse | – | – | – |
| chickpea | Kichererbse | – | – | – |
| vetch | Wicke | – | – | – |
| sainfoin | Esparsette | – | bedingt: siehe **FL** unten | – |
| wheat | Weizen | – | – | 340,72 – [IDB Winterweizen](https://idb.agrarforschung.at/verfahren/bio/biowinterweizen), 3,74 t/ha |
| spelt | Dinkel | – | – | 323,23 – [IDB Dinkel](https://idb.agrarforschung.at/verfahren/bio/biodinkel), 2,95 t/ha |
| triticale | Triticale | – | – | 106,35 – [IDB Triticale](https://idb.agrarforschung.at/verfahren/bio/biotriticale), 3,58 t/ha |
| rye | Roggen | – | – | 20,46 – [IDB Winterroggen](https://idb.agrarforschung.at/verfahren/bio/biowinterroggen), 2,77 t/ha |
| barley | Gerste | – | – | Wintergerste 280,28 – [IDB Wintergerste](https://idb.agrarforschung.at/verfahren/bio/biowintergerste), 4,17 t/ha; Sommergerste 70,42 – [IDB Sommergerste](https://idb.agrarforschung.at/verfahren/bio/biosommergerste), 2,52 t/ha |
| oats | Hafer | – | – | −31,52 – [IDB Hafer](https://idb.agrarforschung.at/verfahren/bio/biohafer), 2,78 t/ha |
| maize | Mais | – | – | 486,24 – [IDB Körnermais](https://idb.agrarforschung.at/verfahren/bio/biokoernermais), 5,55 t/ha |
| rapeseed | Raps | – | 0 – NAPV, Rapsstroh | – |
| turnip_rape | Rübsen | – | – | – |
| sunflower | Sonnenblume | – | – | 568,05 – [IDB Sonnenblumen](https://idb.agrarforschung.at/verfahren/bio/biosonnenblumen), 2,27 t/ha |
| flax | Lein | – | – | – |
| hemp | Hanf | – | – | – |
| camelina | Leindotter | – | – | – |
| potato | Kartoffel | – | – | Speise 2.120,56 – [IDB Speisekartoffeln](https://idb.agrarforschung.at/verfahren/bio/biospeisekartoffeln), 13,73 t/ha; Stärke 885,23 – [IDB Stärkekartoffeln](https://idb.agrarforschung.at/verfahren/bio/biostaerkekartoffeln), 22,20 t/ha (beide nur Bundesgebiet) |
| sugar_beet | Zuckerrübe | – | 0 – NAPV, Rübenblatt | 1.570,05 – [IDB Zuckerrüben](https://idb.agrarforschung.at/verfahren/bio/biozuckerrueben), 50,55 t/ha |
| clover | Klee | – | bedingt: **FL** | – |
| lucerne | Luzerne | – | 20 / 40 – NAPV, Luzerne zur Futternutzung: **< 6 / > 6 t TM/ha** | – |
| clover_grass | Kleegras | – | bedingt: **FL** | – |

**FL – NAPV, Anlage 3 Abschnitt III Tabelle 1, Futterleguminosen nach Umbruch:** Bei Futternutzung einjährig und 10–60 % Leguminosenanteil: **0**; einjährig und > 60 %: **20**; mehrjährig und 10–60 %: **30**; mehrjährig und > 60 %: **40 kg N/ha**. Die Zuordnung von Esparsette zu dieser Klasse ist eine Cropstar-Auslegung und zu bestätigen. Bei ungenutzter Grünbrache gelten andere Zeilen; sie sind hier nicht als Standard eingesetzt.

## Lesung und Umrechnung

- **Anbaupausen zwischen verwandten Kulturen:** Wie in der bestehenden Notiz wären vollständige Erntejahre *zwischen* den Anbauten zu zählen. LF25 nennt Zahlen für einzelne Kulturen und weist auf verwandte Haupt- und Zwischenfrüchte hin, belegt dort aber keine allgemeine numerische Paarregel. Deshalb wird kein Wert als `break_related` ausgegeben.
- **NAPV:** Die Werte sind gesetzliche Anrechnungsgrößen zur Reduktion des N-Bedarfs der Folgekultur, keine Messung der tatsächlichen N-Mineralisierung. Die Repository-Dateien `apps/api/src/cropstar_api/fertilisation_rules/predecessor_credits.csv` und `land_uses.csv` dienten der Zuordnung. Für nicht ausdrücklich genannte Vorfrüchte bleibt die Tabelle leer, auch wenn Cropstar intern eine Null-Fallbackklasse führt.
- **IDB:** Je Bio-Verfahren wurden die angezeigten Vorbelegungen verwendet: Zeitraum **2020–2024**, Hauptproduktionsgebiet **Nordöstliches Flach- und Hügelland**, Schlaggröße **2 ha**, inklusive USt.; soweit angeboten **keine Beregnung**, Pflanzenschutzintensität **Trockengebiet: mittel**, ohne Strohbergung. Die übrigen verfahrensspezifischen Vorbelegungen blieben unverändert. Abgelesen wurde „Deckungsbeitrag“, **vor** sonstigen Leistungen/Prämien. Das ist eine Kalkulation mit periodischen Vorbelegungen, nicht nachgewiesen der Durchschnitt einzelner Jahres-Deckungsbeiträge.

## Ergänzung 22.12.2026

Ölkürbis: N-Wirkung 10 kg N/ha (NAPV, gleiche Tabelle). Kein Bio-Deckungsbeitrag in IDB.

## Lücken und offene Punkte

1. **Keine belastbare einheitliche Quelle für numerische Pausen zwischen verwandten Kulturen** verifiziert. Die Spalte bleibt leer; das bedeutet keine fehlende Krankheitsgefahr.
2. **Luzerne bei genau 6 t TM/ha:** NAPV nennt `< 6` und `> 6`; die Grenze ist offen. Nutzung, Dauer und Leguminosenanteil müssen vor Auswahl eines FL-Werts bekannt sein.
3. **IDB ist ein regionaler Durchschnitt, kein Betriebswert.** Preise, Erträge, Verfahren und Förderung sind betrieblich anzupassen; Schlüssel wie `wheat`, `barley` und `potato` umfassen mehr als das jeweils ausgewählte Verfahren.
4. Leere IDB-Zellen wurden nicht mit konventionellen Werten oder anderen Quellen aufgefüllt. Änderungen der interaktiven Vorbelegungen können spätere Ergebnisse verändern.
