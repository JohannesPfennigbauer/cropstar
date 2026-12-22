# Fruchtfolge: Anbaupausen und Vorfruchthinweise

**Recherche für Cropstar · Stand und Lesedatum: 22. Dezember 2026**

Diese Recherche enthält **Vorschläge zur Bestätigung**, keine freigegebenen App-Werte. Die Angaben sind pflanzenbauliche Orientierung, keine rechtlichen Grenzwerte. Hinweise auf der Planning-Seite sollen neutral bleiben und weder bewerten noch empfehlen.

**Umfang:** 26 Kultur-Schlüssel, 12 Quellen und 58 zugeordnete AMA-Codes. Besonders relevante Abweichungen betreffen Lupine, Soja und Getreide; außerdem ist die Zählweise nicht überall ausdrücklich erklärt.

## 1. Quellenregister

| ID | Titel und Herausgeber | Jahr / Version | URL | Gelesen |
|---|---|---|---|---|
| BOKU | B. Freyer: *Fruchtfolge – Fundament einer nachhaltigen Bio-Landwirtschaft*, BOKU | 2003; PDF, 7 S. | <https://boku.ac.at/fileadmin/data/H03000/H93000/H93300/Personen/Freyer/publikationen/Bioland_FF_2003.pdf> | 22.12.2026 |
| LF25 | *Fruchtfolgegrundsätze im Ökologischen Landbau*, Sächsisches Landesamt für Umwelt, Landwirtschaft und Geologie | 2., überarbeitete Auflage; Redaktionsschluss 12.03.2025; PDF, 12 S. | <https://publikationen.sachsen.de/bdb/artikel/41315/documents/71946> | 22.12.2026 |
| LF08 | *Fruchtfolgegrundsätze im Ökologischen Landbau*, Sächsisches Landesamt für Umwelt, Landwirtschaft und Geologie | Redaktionsschluss Juni 2008; PDF, 8 S. | <https://vs.schule.at/fileadmin/DAM/Gegenstandsportale/HLFS/Biologische_Landwirtschaft/Dateien/Fruchtfolggestaltung.pdf> | 22.12.2026 |
| BA-SOJA | *Kulturblatt Sojabohne*, BIO AUSTRIA | April 2007; PDF, 3 S. | <https://www.bio-austria.at/app/uploads/kulturblatt_sojabohne.pdf> | 22.12.2026 |
| LFI17 | *Biofrühjahrsanbau 2017*, Ländliches Fortbildungsinstitut Österreich; Redaktion LK NÖ und FiBL Österreich | 2017; PDF, 36 S. | <https://www.bio-net.at/fileadmin/bionet/documents/bionet_biofruehjahrsanbau_2017.pdf> | 22.12.2026 |
| AG-ERB | *Erbse*, AGES | aktualisiert 19.10.2026 | <https://www.ages.at/pflanze/biodiversitaet/huelsenfrucht-im-fokus/erbse> | 22.12.2026 |
| AG-LIN | *Linse*, AGES | aktualisiert 19.10.2026 | <https://www.ages.at/pflanze/biodiversitaet/huelsenfrucht-im-fokus/linse> | 22.12.2026 |
| AG-SOJ | *Sojabohne*, AGES | aktualisiert 19.10.2026 | <https://www.ages.at/pflanze/biodiversitaet/huelsenfrucht-im-fokus/sojabohne> | 22.12.2026 |
| AG-KICH | *Kichererbse*, AGES | aktualisiert 19.10.2026 | <https://www.ages.at/pflanze/biodiversitaet/huelsenfrucht-im-fokus/kichererbse> | 22.12.2026 |
| AG-SKL | *Sklerotienkrankheit der Sojabohne*, AGES | aktualisiert 17.01.2022 | <https://www.ages.at/pflanze/pflanzengesundheit/schaderreger-von-a-bis-z/sklerotienkrankheit-der-sojabohne> | 22.12.2026 |
| LK-LUP | *Bio-Süßlupine*, Landwirtschaftskammer Oberösterreich | veröffentlicht 20.04.2021; Stand 01/2025 | <https://ooe.lko.at/bio-s%C3%BC%C3%9Flupine+2400+3413500> | 22.12.2026 |
| LK-CAM | *Bio Leindotter*, Landwirtschaftskammer Oberösterreich | 03.03.2023 | <https://ooe.lko.at/bio-leindotter-camelina-sativa+2400+3809278> | 22.12.2026 |
| AMA-CSV | Cropstar-Zuordnungstabelle AMA/Hauptkategorie | Arbeitsstand im Repository am 22.12.2026; CSV, Spalten `ama_code`, `ama_name`, `hcat_code` | `/home/jpf/dev/cropstar/apps/api/src/cropstar_api/land_use/ama_hcat.csv` | 22.12.2026 |

Die PDF-Angaben unten beziehen sich auf die im Dokument gedruckten Seiten; bei den genannten PDFs stimmen diese mit den PDF-Seiten überein.

## 2. Zählweise und Normalisierung

### Vorgeschlagenes Feld

`min_years_between` ist die **Mindestzahl vollständiger Erntejahre zwischen zwei Anbauten**, ohne die beiden Anbaujahre selbst.

- `6` und letzter Anbau 2025: Zwischenjahre 2026–2031; frühester erneuter Anbau **2032**.
- „alle 5 Jahre“, sofern als Abstand der Anbaujahre gemeint: `5 − 1 = 4`; 2025 → **2030**.
- `0` wäre unmittelbare Folge im nächsten Erntejahr; **unbekannt ist nicht `0`**.
- Bei einer Quellenspanne steht in Tabelle A die **untere Grenze** als Kandidat, die gesamte Spanne bleibt im Originaltext erhalten. Das ist keine Mittelung und keine Auswahl für den Betrieb.
- `null` bedeutet: Aus der Quelle kann kein belastbarer einzelner Selbstfolge-Wert abgeleitet werden.

### Zählweise der verwendeten Quellen

| Quelle | Quellenwortlaut / Aussage | Umrechnung und Sicherheit |
|---|---|---|
| LF25, S. 10 | Tabellenüberschrift „Anbaupause (Jahre)“ | Als Zwischenjahre interpretiert: `N → N`. Die Endpunktzählung wird nicht ausdrücklich erläutert; **vor Übernahme bestätigen**. |
| LF08, S. 6 | „Anbaupausen (Jahre)“ | Wie LF25: `N → N`, mit derselben Einschränkung. |
| BOKU, S. 7 | „Notwendige Anbaupausen in Jahren“ | Als Zwischenjahre interpretiert: `N → N`. Keine explizite Beispielrechnung. |
| BA-SOJA, S. 1 | „Anbaupause von 1 - 2 Jahren“ | Als Zwischenjahre interpretiert: `1–2 → 1–2`. Keine explizite Beispielrechnung. |
| LFI17, S. 33 | „Anbaupausen … von 6 bis 9 Jahren“ | Als Zwischenjahre interpretiert: `6–9 → 6–9`. Die Quelle verwendet daneben „Anbauabstände“; deren Endpunkte werden hier nicht definiert. |
| AG-ERB, Landwirtschaftliche Aspekte | „Anbaupausen von mindestens 6 Jahren“ | Als sechs Zwischenjahre interpretiert: `6 → 6`; Endpunkte nicht ausdrücklich erklärt. |
| AG-LIN, Landwirtschaftliche Aspekte | „Anbaupause von 4 bis 6 Jahren“ | Als Zwischenjahre interpretiert: `4–6 → 4–6`; Endpunkte nicht ausdrücklich erklärt. |
| AG-KICH, Landwirtschaftliche Aspekte | „Zu jeglichen anderen Hülsenfrüchten … mindestens fünf Jahren“ | Als `5` Zwischenjahre **zwischen Kichererbse und anderen Hülsenfrüchten** interpretiert; keine selbständige Selbstfolgezahl. Endpunkte nicht ausdrücklich erklärt. |
| LK-LUP, Fruchtfolge | „Anbaupausen von fünf bis sechs Jahren“; bei Raps, Soja und Sonnenblumen „sechs Jahren“ | Als Zwischenjahre interpretiert: `5–6 → 5–6`, beziehungsweise `6 → 6`; krankheitsbezogene Einschränkung beachten. |
| LK-CAM, Fruchtfolge | „Anbaupause von mindestens drei Jahren“ | Als drei Zwischenjahre interpretiert: `3 → 3`; Endpunkte und die genaue Reichweite auf andere Arten sind nicht ausdrücklich definiert. |
| AG-SOJ, Landwirtschaftliche Aspekte | „nur alle vier bis fünf Jahre hintereinander“ | Bei Deutung als Wiederkehrintervall `4–5 → 3–4` Zwischenjahre. Die Formulierung ist widersprüchlich; **kein belastbarer Einzelwert ohne Rückfrage**. |
| AG-SKL, Vorbeugung und Bekämpfung | „mindestens vierjährigen (besser sechsjährigen) Fruchtwechsel“ | Nicht eindeutig, ob Wiederkehrintervall oder Zwischenjahre; daher **nicht automatisch umgerechnet**. |

**Wichtig:** Die Gleichsetzung von „Anbaupause“ mit exklusiven Zwischenjahren ist hier eine offengelegte Arbeitsannahme, nicht für jede Quelle ausdrücklich bewiesen. Tabelle A ist deshalb kein automatisch importierbarer Datensatz.

## 3. Tabelle A – Anbaupausen

`family_key` beschreibt nur ausdrücklich genannte Beziehungen. Er bedeutet **nicht**, dass automatisch derselbe Zahlenwert für jedes mögliche Artenpaar dieser Familie gilt. Eine Zahlenangabe mit `*` ist die untere Grenze einer Quellenspanne; `null` ist unbekannt.

| crop_key | Deutscher Name | min_years_between | Originalwortlaut | Quelle | family_key | Hinweis |
|---|---|---:|---|---|---|---|
| pea | Erbse, einschließlich Peluschke | 6 | „mindestens 6 Jahren“ | AG-ERB, Landwirtschaftliche Aspekte | `grain_legumes` | Andere Hülsenfrüchte sowie Raps, Lein und Sonnenblume nennt AGES wegen gemeinsamer Krankheiten; keine allgemeine Sechs-Jahre-Paarregel angegeben. |
| pea | Erbse | 6* | „6 bis 9 Jahren“ | LFI17, S. 33 | `grain_legumes` | Bei nachgewiesen stärkerem Befall bis 10 Jahre; Erbse-Getreide-Gemenge hinsichtlich bodenbürtiger Krankheiten ähnlich wie Reinsaat. |
| pea | Erbse | 4* | „4–6“ | BOKU, S. 7, Tab. 9 | — | Ältere, abweichende Angabe. |
| faba_bean | Ackerbohne | 3 | „3“ | LF25, S. 10 | `grain_legumes` | LF08 nennt 3–5; keine pauschale Paarzahl aus der Familienzuordnung ableiten. |
| lupin | Lupine | 5* | „fünf bis sechs Jahren“ | LK-LUP, Fruchtfolge | `grain_legumes` | Quelle behandelt blaue, weiße und gelbe Lupine. Zu Raps, Soja und Sonnenblume nennt sie sechs Jahre wegen Sklerotinia. |
| lupin | Lupine | 3* | „3–4“ | LF25, S. 10 | — | Abweichung gegenüber LK-LUP. |
| soy | Sojabohne | 1* | „1 - 2 Jahren“ | BA-SOJA, S. 1 | `sclerotinia_hosts` | Ältere BIO-AUSTRIA-Angabe; neuere AGES-Angabe unten separat. |
| soy | Sojabohne | null | „alle vier bis fünf Jahre hintereinander“ | AG-SOJ, Landwirtschaftliche Aspekte | `sclerotinia_hosts` | Bei Wiederkehrintervall wären es 3–4 Zwischenjahre; Wortlaut vor Auswahl klären. |
| soy | Sojabohne | 3* | „3–4“ | LF25, S. 10 | — | Als Anbaupause interpretiert. |
| lentil | Linse | 4* | „4 bis 6 Jahren“ | AG-LIN, Landwirtschaftliche Aspekte | `grain_legumes` | LF25 nennt 5 Jahre; Bereich nicht zu einem Mittelwert machen. |
| lentil | Linse | 5 | „5“ | LF25, S. 10 | — | Alternative Quelle. |
| chickpea | Kichererbse | 5* | „5–6“ | LF25, S. 10 | `grain_legumes` | AG-KICH nennt zusätzlich fünf Jahre zu **anderen** Hülsenfrüchten. |
| vetch | Wicke | 3* | „Peluschke, Wicke, Esparsette 3–5“ | LF25, S. 10 | `grain_legumes` | Art- und Nutzungsunterschiede prüfen. |
| sainfoin | Esparsette | 3* | „Peluschke, Wicke, Esparsette 3–5“ | LF25, S. 10 | — | LF08 nennt für Esparsette im Hauptfutter- und Zwischenfruchtbau 4–7. |
| wheat | Weizen | 2 | „Winterweizen 2“ | LF25, S. 10 | `cereals_with_take_all` | Explizit Winterweizen; Übertragung auf Sommer- und Hartweizen ist offen. BOKU nennt Weizen 3–4. |
| wheat | Weizen | 3* | „Weizen**, Gerste, Hafer 3–4“ | BOKU, S. 7, Tab. 9 | — | Bei Steinbranderregern laut Fußnote auch länger. |
| spelt | Dinkel | 2 | „Triticale, Dinkel 2“ | LF25, S. 10 | `cereals_with_take_all` | LF08 nennt 2–3. |
| triticale | Triticale | 2 | „Triticale, Dinkel 2“ | LF25, S. 10 | `cereals_with_take_all` | LF08 nennt 2–3. |
| rye | Roggen | 1* | „1–2“ | LF25, S. 10 | `cereals_with_take_all` | Bereich; keine allgemeine Pause für alle Getreidearten. |
| barley | Gerste, Winterform | 1* | „Wintergerste 1–2“ | LF25, S. 10 | `cereals_with_take_all` | LF08 nennt für Wintergerste 2–3. |
| barley | Gerste, Sommerform | 2 | „Sommergerste 2“ | LF25, S. 10 | `cereals_with_take_all` | Ein gemeinsamer `barley`-Wert verliert den Formunterschied. |
| oats | Hafer | 3* | „3–5“ | LF25, S. 10 | — | Begründung Getreidezystenälchen; nicht automatisch als Schwarzbeinigkeitspflanze behandeln. |
| maize | Mais | 1* | „1–2“ | LF25, S. 10 | — | Krankheits- und Maiswurzelbohrer-Kontext; Verwendung und lokale Lage prüfen. |
| rapeseed | Raps | 3* | „Raps, Rübsen 3–4“ | LF25, S. 10 | `crucifers` | Verwandte Arten und Zwischenfrüchte beachten; keine universelle Paarzahl behauptet. |
| turnip_rape | Rübsen | 3* | „Raps, Rübsen 3–4“ | LF25, S. 10 | `crucifers` | Winter- und Sommerform zusammengefasst. |
| sunflower | Sonnenblume | 6 | „6“ | LF25, S. 10 | `sclerotinia_hosts` | BOKU nennt 7–8 Jahre. |
| sunflower | Sonnenblume | 7* | „7–8“ | BOKU, S. 7, Tab. 9 | — | Alternative ältere Angabe. |
| potato | Kartoffel | 3* | „3–4“ | LF25, S. 10 | — | Unter anderem Kartoffelzystenälchen und Rhizoctonia. |
| sugar_beet | Zuckerrübe | 4* | „4–5“ | LF25, S. 10 | — | BOKU nennt 3–6 Jahre. |
| clover | Kleearten | 4* | „Kleearten … 4–7“ | LF25, S. 10 | `forage_legumes` | AMA-Code unterscheidet die Art nicht. LF08 nennt für einzelne Kleearten unterschiedliche Werte. |
| lucerne | Luzerne | 4* | „4–5“ | LF25, S. 10 | `forage_legumes` | BOKU nennt 4–6; andere Leguminosen nicht pauschal gleichsetzen. |
| clover_grass | Kleegras | 3* | „3–4“ | LF25, S. 10 | `forage_legumes` | Mischung und mehrjähriger Bestand: Ende des letzten Nutzungsjahres berücksichtigen. |
| flax | Lein, Öl- und Faserlein | 6 | „6“ | LF25, S. 10 | — | BOKU nennt 4–6. Leindotter ist **nicht** Lein. |
| hemp | Hanf | 3 | „3“ | LF25, S. 10 | — | Quelle nennt Fusariosen; BOKU beschreibt Hanf als selbstverträglich. |
| camelina | Leindotter | 3 | „mindestens drei Jahren“ | LK-CAM, Fruchtfolge | `crucifers` | Nicht selbstverträglich; Quelle nennt auch Raps und Senf sowie Sklerotinia-Wirtspflanzen. Zahlenreichweite auf jedes Paar ungeklärt. |

### Beziehungen zwischen Arten

| family_key | Quellenbezogene Beziehung | Quelle |
|---|---|---|
| `grain_legumes` | Kichererbse zu **anderen Hülsenfrüchten**: fünf Jahre Pause; als fünf Zwischenjahre interpretiert. Nicht als allgemeine Fünf-Jahre-Regel zwischen beliebigen Leguminosenpaaren verwenden. | AG-KICH, Landwirtschaftliche Aspekte |
| `grain_legumes` | Erbse: andere Hülsenfrüchte werden wegen gemeinsamer Krankheiten ebenfalls angesprochen; dafür wird dort keine gesonderte Paarzahl genannt. | AG-ERB, Landwirtschaftliche Aspekte |
| `sclerotinia_hosts` | In Fruchtfolgen mit **Lupine und Raps, Soja oder Sonnenblume**: sechs Jahre wegen Sklerotinia; als Zwischenjahre interpretiert. | LK-LUP, Fruchtfolge |
| `crucifers`, `grain_legumes` | Pausen auch zwischen verwandten Arten sowie Haupt- und Zwischenfrüchten beachten. Die Quelle gibt **keine einheitliche Familienzahl** an. | LF25, S. 10, Fußtext |
| `crucifers` | Leindotter nicht selbstverträglich; Raps und Senf werden als andere Kreuzblütler genannt. Ob die genannte Dreijahrespause für jedes Paar gilt, bleibt offen. | LK-CAM, Fruchtfolge |
| `cereals_with_take_all` | Die Quellen nennen einzelne Getreide und Fußkrankheiten; eine gemeinsame numerische Pause für alle Getreidepaare ist hier **nicht verifiziert**. | LF25, S. 10 |

## 4. Tabelle B – AMA-Code-Zuordnung

Quelle aller Codes, Namen und `hcat_code`: **AMA-CSV**. Die Zuordnung ist ein Vorschlag anhand des Kultur-Namens, keine Aussage über gesetzliche Klassifikation.

- Winter- und Sommerformen erhalten denselben Schlüssel. Das bestätigt **nicht**, dass für beide derselbe Pausenwert gilt.
- `wheat` umfasst hier Weich- und Hartweizen; die Übertragbarkeit des LF25-Winterweizenwerts auf Hartweizen ist offen.
- Peluschke wird `pea` zugeordnet; die Quelle unterscheidet teilweise Nutzungsformen.
- Schrägstrich-Codes und Gemenge bleiben vorerst unzugeordnet. LFI17 behandelt zwar Erbse-Getreide-Gemenge hinsichtlich bodenbürtiger Krankheiten, begründet aber noch keine vollständige Einzelkultur-Zuordnung für alle Zwecke.

| ama_code | ama_name | hcat_code | crop_key |
|---:|---|---|---|
| 105 | KÖRNERMAIS | 3301010600 | maize |
| 106 | MAIS CORN-COB-MIX (CCM) | 3301010600 | maize |
| 107 | ZUCKERMAIS | 3301010600 | maize |
| 109 | SILOMAIS | 3301090400 | maize |
| 110 | WINTERGERSTE | 3301010401 | barley |
| 111 | SOMMERGERSTE | 3301010402 | barley |
| 112 | WINTERHAFER | 3301010501 | oats |
| 116 | WINTERTRITICALE | 3301010801 | triticale |
| 135 | GRÜNMAIS | 3301090400 | maize |
| 137 | SOMMERWEICHWEIZEN | 3301010102 | wheat |
| 138 | WINTERWEICHWEIZEN | 3301010101 | wheat |
| 141 | SOMMERROGGEN | 3301010302 | rye |
| 142 | WINTERROGGEN | 3301010301 | rye |
| 145 | WINTERDINKEL (SPELZ) | 3301011001 | spelt |
| 146 | SOMMERDINKEL (SPELZ) | 3301011002 | spelt |
| 155 | SOMMERHAFER | 3301010502 | oats |
| 157 | SOMMERTRITICALE | 3301010802 | triticale |
| 165 | WINTERHARTWEIZEN (DURUM) | 3301010201 | wheat |
| 166 | SOMMERHARTWEIZEN (DURUM) | 3301010202 | wheat |
| 173 | SAATMAISVERMEHRUNG | 3301010600 | maize |
| 181 | SOMMERGERSTE (HERBSTANBAU) | 3301010402 | barley |
| 201 | KÖRNERERBSEN | 3301020600 | pea |
| 202 | ACKERBOHNEN (PUFFBOHNEN) | 3301020100 | faba_bean |
| 203 | SÜSSLUPINEN | 3301020700 | lupin |
| 207 | BITTERLUPINEN | 3301020700 | lupin |
| 209 | ESPARSETTE | 3301020300 | sainfoin |
| 210 | PELUSCHKEN | 3301020600 | pea |
| 211 | WINTERACKERBOHNEN | 3301020100 | faba_bean |
| 212 | SOMMERACKERBOHNEN | 3301020100 | faba_bean |
| 213 | WINTERKÖRNERERBSEN | 3301020600 | pea |
| 214 | SOMMERKÖRNERERBSEN | 3301020600 | pea |
| 301 | WINTERRAPS | 3301060401 | rapeseed |
| 302 | SOMMERRAPS | 3301060403 | rapeseed |
| 303 | WINTERRÜBSEN | 3301290200 | turnip_rape |
| 304 | SOMMERRÜBSEN | 3301290200 | turnip_rape |
| 307 | SONNENBLUMEN | 3301060500 | sunflower |
| 308 | SOJABOHNEN | 3301160000 | soy |
| 310 | ÖLLEIN (NICHT ZUR FASERGEWINNUNG) | 3301060702 | flax |
| 513 | FRÜHKARTOFFELN | 3301030000 | potato |
| 519 | STÄRKEINDUSTRIEKARTOFFELN | 3301030000 | potato |
| 524 | SPEISEKARTOFFELN | 3301030000 | potato |
| 525 | SPEISEINDUSTRIEKARTOFFELN | 3301030000 | potato |
| 527 | SAATKARTOFFELN | 3301030000 | potato |
| 528 | FUTTERKARTOFFELN | 3301030000 | potato |
| 622 | LINSEN | 3301020500 | lentil |
| 623 | KICHERERBSEN | 3301020200 | chickpea |
| 624 | SOMMERWICKEN | 3301090305 | vetch |
| 625 | WINTERWICKEN | 3301090305 | vetch |
| 627 | SOMMERLINSEN | 3301020500 | lentil |
| 628 | WINTERLINSEN | 3301020500 | lentil |
| 633 | KLEE | 3301090303 | clover |
| 634 | KLEEGRAS | 3301090303 | clover_grass |
| 635 | LUZERNE | 3301090301 | lucerne |
| 651 | ZUCKERRÜBEN | 3301290700 | sugar_beet |
| 657 | FLACHS (FASERLEIN) ZUR FASERERZEUGUNG | 3301060701 | flax |
| 658 | HANF | 3301061000 | hemp |
| 681 | GRÜNSCHNITTROGGEN | 3301010300 | rye |
| 689 | LEINDOTTER | 3301061500 | camelina |

### Nicht zugeordnete Acker- und angrenzende Feldcodes

Die folgende Bestandsaufnahme umfasst die in AMA-CSV vorhandenen Feldcodebereiche 105–311, 506–699 und 751–777. Sie schließt auch unklare Sammel-, Gemüse-, Brache- und einzelne Dauerkulturbezeichnungen ein, damit diese nicht unbemerkt verschwinden. **636 Wechselwiese und 642 Ackerweide** sind wegen ihrer Grünland-Hauptkategorie separat und nicht in dieser Liste enthalten. Landschaftselemente, allgemeines Grünland, Obst-, Wein-, Gewächshaus- und Forstcodes außerhalb dieser Bereiche sind nicht Gegenstand der Bestandsaufnahme.

| ama_code | ama_name | hcat_code |
|---:|---|---|
| 113 | WINTERMENGGETREIDE | 3301011101 |
| 114 | SOMMERMENGGETREIDE | 3301011102 |
| 115 | ERBSEN - GETREIDE GEMENGE | 3301020600 |
| 117 | SORGHUM | 3301010900 |
| 118 | HIRSE | 3301010900 |
| 119 | BUCHWEIZEN | 3301150200 |
| 120 | KANARIENSAAT | 3301011400 |
| 125 | WINTERGERSTE / FELDGEMÜSE | 3301010401 |
| 126 | SOMMERGERSTE / FELDGEMÜSE | 3301010402 |
| 127 | WINTERMENGGETREIDE / FELDGEMÜSE | 3301011101 |
| 128 | SOMMERMENGGETREIDE / FELDGEMÜSE | 3301011102 |
| 129 | ERBSEN - GETREIDE GEMENGE / FELDGEMÜSE | 3301020600 |
| 130 | WINTERTRITICALE / FELDGEMÜSE | 3301010801 |
| 131 | MAIS CORN-COB-MIX (CCM) / FELDGEMÜSE | 3301010600 |
| 132 | HIRSE / FELDGEMÜSE | 3301010900 |
| 134 | ZUCKERMAIS / FELDGEMÜSE | 3301010600 |
| 139 | SOMMERWEICHWEIZEN / FELDGEMÜSE | 3301010102 |
| 140 | WINTERWEICHWEIZEN / FELDGEMÜSE | 3301010101 |
| 143 | SOMMERROGGEN / FELDGEMÜSE | 3301010302 |
| 144 | WINTERROGGEN / FELDGEMÜSE | 3301010301 |
| 148 | WINTERDINKEL (SPELZ) / FELDGEMÜSE | 3301011001 |
| 149 | EMMER ODER EINKORN (SOMMERUNG) | 3301011202 |
| 150 | EMMER ODER EINKORN (WINTERUNG) | 3301011201 |
| 151 | EMMER ODER EINKORN (SOMMERUNG) / FELDGEMÜSE | 3301011202 |
| 152 | EMMER ODER EINKORN (WINTERUNG) / FELDGEMÜSE | 3301011201 |
| 153 | WINTERGERSTE / BUCHWEIZEN | 3301010401 |
| 154 | SUDANGRAS | 3301010900 |
| 156 | SOMMERHAFER / FELDGEMÜSE | 3301010502 |
| 158 | SOMMERTRITICALE / FELDGEMÜSE | 3301010802 |
| 159 | FRÜHKARTOFFELN / MAIS | 3301030000 |
| 160 | WINTERWEICHWEIZEN / BUCHWEIZEN | 3301010101 |
| 161 | SOMMERGERSTE / BUCHWEIZEN | 3301010402 |
| 162 | WINTERTRITICALE / FUTTERRÜBE | 3301010801 |
| 164 | ERBSEN - GETREIDE GEMENGE / BUCHWEIZEN | 3301020600 |
| 167 | WINTERHARTWEIZEN (DURUM) / FELDGEMÜSE | 3301010201 |
| 168 | SOMMERHARTWEIZEN (DURUM) / FELDGEMÜSE | 3301010202 |
| 169 | WINTERHARTWEIZEN (DURUM) / BUCHWEIZEN | 3301010201 |
| 170 | SOMMERHARTWEIZEN (DURUM) / BUCHWEIZEN | 3301010202 |
| 171 | WINTERTRITICALE / HIRSE | 3301010801 |
| 172 | MAIS / KÄFERBOHNEN IN GETRENNTEN REIHEN | 3301010600 |
| 174 | WINTERGERSTE/SILOMAIS | 3301010401 |
| 175 | WINTERGERSTE/KÖRNERMAIS | 3301010401 |
| 176 | WINTERGERSTE/KLEEGRAS | 3301010401 |
| 177 | WINTERGERSTE/FUTTERGRÄSER | 3301010401 |
| 178 | WINTERGERSTE/KLEE | 3301010401 |
| 179 | REIS | 3301990000 |
| 180 | KRESSE | 3301070000 |
| 182 | SOMMERGERSTE (HERBSTANBAU) / FELDGEMÜSE | 3301010402 |
| 183 | SOMMERGERSTE (HERBSTANBAU) / BUCHWEIZEN | 3301010402 |
| 184 | KLEEGRAS / SILOMAIS | 3301090303 |
| 185 | SOMMERHAFER / KLEEGRAS | 3301010502 |
| 204 | KÖRNERERBSEN / FELDGEMÜSE | 3301020600 |
| 205 | ACKERBOHNEN (PUFFBOHNEN) / FELDGEMÜSE | 3301020100 |
| 206 | ACKERBOHNEN - GETREIDE GEMENGE | 3301020100 |
| 208 | ACKERBOHNEN / ERBSENGEMENGE | 3301020100 |
| 309 | SOJABOHNEN / SOMMERWICKEN IN GETRENNTEN REIHEN | 3301160000 |
| 311 | ÖLLEIN (NICHT ZUR FASERGEWINNUNG) / FELDGEMÜSE | 3301060702 |
| 506 | SENF | 3301210100 |
| 509 | SOMMERMOHN | 3301060602 |
| 510 | WINTERMOHN | 3301060601 |
| 520 | FRÜHKARTOFFELN / FELDGEMÜSE | 3301030000 |
| 526 | SPEISEKARTOFFELN / FELDGEMÜSE | 3301030000 |
| 529 | FRÜHKARTOFFELN / BUCHWEIZEN | 3301030000 |
| 535 | SOMMERKÜMMEL | 3301061211 |
| 536 | WINTERKÜMMEL | 3301061211 |
| 537 | JOHANNISKRAUT | 3301061234 |
| 538 | HEILPFLANZEN | 3301061200 |
| 539 | GEWÜRZPFLANZEN | 3301061200 |
| 540 | GEWÜRZFENCHEL | 3301170000 |
| 626 | PLATTERBSEN | 3301020600 |
| 631 | FUTTERRÜBEN (RUNKELRÜBEN, BURGUND KOHLRÜBEN) | 3301290400 |
| 637 | FUTTERGRÄSER | 3301090100 |
| 638 | WICKEN - GETREIDE GEMENGE | 3301090305 |
| 641 | ENERGIEGRAS | 3301090100 |
| 653 | FELDGEMÜSE OHNE ERNTE | 3301070000 |
| 654 | BLUMEN UND ZIERPFLANZEN | 3301080000 |
| 661 | SONSTIGE ACKERFLÄCHEN | 3301990000 |
| 663 | FUTTERGRÄSER / FELDGEMÜSE | 3301090100 |
| 664 | KLEE / FELDGEMÜSE | 3301090303 |
| 665 | KLEEGRAS / FELDGEMÜSE | 3301090303 |
| 671 | SONSTIGE ACKERKULTUREN | 3301990000 |
| 676 | FELDGEMÜSE EINLEGEGURKEN | 3301140100 |
| 679 | SONSTIGES FELDFUTTER | 3399000000 |
| 680 | MARIENDISTELN | 3301061300 |
| 682 | PHACELIA | 3301061400 |
| 686 | ELEFANTENGRAS (CHINASCHILF, MISCANTHUS SINENSIS) | 3301090200 |
| 690 | ÖLRETTICH | 3301290600 |
| 691 | RÜBENVERMEHRUNG | 3301290200 |
| 694 | FELDGEMÜSE MEHRKULTURIG | 3301070000 |
| 696 | FELDGEMÜSE EINKULTURIG | 3301070000 |
| 697 | FELDGEMÜSE VERARBEITUNG EINKULTURIG | 3301070000 |
| 698 | FELDGEMÜSE VERARBEITUNG MEHRKULTURIG | 3301070000 |
| 699 | FELDGEMÜSE FRISCHMARKT UND VERARBEITUNG MEHRKULTURIG | 3301070000 |
| 751 | ÖLKÜRBIS | 3301140400 |
| 752 | SONSTIGE ÖLFRÜCHTE (SAFLOR, ...) | 3301060800 |
| 755 | ERDBEEREN | 3301130000 |
| 756 | ERDBEEREN / FELDGEMÜSE | 3301130000 |
| 758 | AMARANTH | 3301150100 |
| 759 | QUINOA | 3301150300 |
| 763 | GRÜNSCHNITTROGGEN / SUDANGRAS | 3301010300 |
| 764 | GRÜNSCHNITTROGGEN / MAIS | 3301010300 |
| 765 | GRÜNSCHNITTROGGEN / HIRSE | 3301010300 |
| 766 | GRÜNSCHNITTROGGEN / SONNENBLUME | 3301010300 |
| 767 | ROLLRASEN | 3301090207 |
| 768 | SPEISEKÜRBIS | 3301140400 |
| 769 | TOPINAMBUR | 3301180000 |
| 771 | GRÜNBRACHE | 3301110000 |
| 772 | GINKGO | 3303090000 |
| 773 | BIENENTRACHTBRACHE | 3301110000 |
| 774 | DURCHWACHSENE SILPHIE | 3301084400 |
| 775 | SALBEI (CHIA) | 3301190000 |
| 776 | WINTERGERSTE/SOJABOHNEN | 3301010401 |
| 777 | GRÜNSCHNITTROGGEN / SENF | 3301010300 |

## 5. Tabelle C – Neutrale Fruchtfolgehinweise

Die Kategorien sind grob. Ein Hinweis darf nur erscheinen, wenn seine **im Text genannte Kulturkonstellation** zutrifft; aus einem Beispiel folgt keine Aussage über sämtliche Arten des Kategoriepaars. Texte sind Entwürfe zur Bestätigung.

| Vorherige Kategorie | Folgende Kategorie | Hinweis für den Hover | Quelle |
|---|---|---|---|
| cereals | cereals | Weizen nach Weizen: Pflanzenreste und Boden können Schaderreger und bestimmte Unkräuter erhalten. | BOKU, S. 7; LF25, S. 10 |
| cereals | legumes | Soja nach Getreide: Die Unkrautwirkung der Vorfrucht ist bei langsamer Jugendentwicklung relevant. | AG-SOJ, Landwirtschaftliche Aspekte |
| legumes | cereals | Nach Soja bleibt weniger Stickstoff aus Ernteresten als nach Kleegras oder Luzerne. | BA-SOJA, S. 1, Fruchtfolge |
| legumes | cereals | Nach Lupine kann Stickstoff für die Folgekultur nachgeliefert werden. | LK-LUP, Fruchtfolge |
| fodder | cereals | Nach Kleegras oder Luzerne kann beim Umbruch Leguminosenstickstoff freigesetzt werden. | BOKU, S. 3 |
| fodder | root_crops | Kartoffeln nach Klee: Drahtwurm und eine frühe Stickstofffreisetzung können eine Rolle spielen. | BOKU, S. 1 |
| fodder | legumes | Bei Erbsen unmittelbar nach Luzerne können Wurzelausscheidungen die Erbsenentwicklung beeinträchtigen. | BOKU, S. 7 |
| legumes | oilseeds | Lupine und Raps oder Sonnenblume teilen eine Anfälligkeit für Sklerotinia. | LK-LUP, Fruchtfolge |
| oilseeds | oilseeds | Raps und Leindotter gehören zu den Kreuzblütlern und können gemeinsame Fruchtfolgekrankheiten betreffen. | LK-CAM, Fruchtfolge |
| oilseeds | oilseeds | Pflanzenreste von Leindotter können die Keimung von anschließendem Öllein hemmen. | LK-CAM, Fruchtfolge |

Für `vegetables` und `fallow` wurde kein ausreichend spezifischer, allgemein auf die Kategorie übertragbarer Paarhinweis verifiziert. Auch die übrigen nicht aufgeführten Paare bleiben leer; **leer bedeutet nicht wirkungslos**.

## 6. Offene Punkte und Grenzen

1. **Zählweise bestätigen.** Keine der in Tabelle A als „Anbaupause“ zitierten Quellen liefert hier eine explizite Jahresreihe mit beiden Endpunkten. Die Normalisierung `N → N` ist eine plausible, dokumentierte Annahme. AG-SOJ und AG-SKL sind besonders klärungsbedürftig.
2. **Keine automatische Auswahl aus Spannen oder Konflikten.** Beispiele: Lupine LK-LUP 5–6 versus LF25 3–4; Soja BA-SOJA 1–2 versus LF25 3–4 und die mehrdeutige AG-SOJ-Formulierung; Sonnenblume LF25 6 versus BOKU 7–8; Wintergerste LF25 1–2 versus LF08 2–3.
3. **Familienregeln sind gerichtet und erregerbezogen.** Ein einzelnes `family_key` mit einer universellen Zahl würde die Quellen überdehnen. Erforderlich wären mindestens Quellangabe, betroffene Artenpaare, Richtung, Zweck und ggf. Haupt-/Zwischenfrucht.
4. **Art und Form fehlen teilweise im AMA-Code.** Klee ist nicht bis zur Art aufgelöst; `barley` fasst Formen mit unterschiedlichen Quellenwerten zusammen. Die Übertragung von Winterweizen auf Sommer- und Hartweizen sowie von Reinsaatwerten auf alle Nutzungsformen ist nicht bestätigt.
5. **Gemenge und Mehrfachkulturen:** Ein einzelner `crop_key` bildet mehrere gleichzeitige oder aufeinanderfolgende Kulturen nicht ab. LFI17, S. 33, liefert eine krankheitsbezogene Aussage zu Erbse-Getreide-Gemengen, aber keine vollständige allgemeine Mappingregel.
6. **Nicht verifizierte Selbstfolgewerte:** Insbesondere Buchweizen, Hirse, Senf, Ölrettich, Ölkürbis und Platterbse bleiben ohne Zahl und ohne Mapping in Tabelle B. Ein fehlender Wert ist nicht als Nullpause zu interpretieren.
7. **Mehrjährige Bestände und Zwischenfrüchte:** Für die Berechnung ist zu entscheiden, welches letzte Ernte-/Nutzungsjahr bei Luzerne und Kleegras zählt und wie Zwischenfrüchte, Untersaaten und Mischungen historisiert werden. LF25, S. 10, bezieht verwandte Haupt- und Zwischenfrüchte ausdrücklich ein.
8. **Kategorie-Hinweise:** Tabelle C enthält bewusst nur belegte konkrete Konstellationen. Eine Anzeige allein aufgrund zweier breiter Kategorien könnte falsche Verallgemeinerungen erzeugen; Kulturfilter oder entsprechend eingeschränkte Texte sind nötig.
9. **Standortübertragung:** Die sächsischen Werte sind Bio-Ackerbauquellen, aber keine speziell für Ostösterreich validierten Betriebswerte. Krankheitshistorie, Boden, Klima und Nutzungsform bleiben relevant.
10. **Freigabe:** Vor Verwendung Originalquellen, Zählannahmen, Artenzuordnung und den jeweils gewählten Wert mit der bewirtschaftenden Person bestätigen.
