# Fertilisation planning, records and reporting — Austrian legal basis

Research note for the **Düngebericht** milestone (`plans/roadmap.md`). It explains the
rules and — above all — **how the calculations work**, so the report and the planning view
can be built from versioned data instead of hard-coded numbers.

- **Read on:** 14 Dec 2026. All legal texts below were read in the version in force that day.
- **Rule of thumb for sources:** _Primary_ = legal text (RIS), ministerial Sonderrichtlinie,
  BML guideline, AMA Informationsblatt/Merkblatt. _Secondary_ = Chamber of Agriculture
  (_Landwirtschaftskammer_, LK) pages; they are only listed as pointers.
- **Not legal advice.** Cropstar shows limits and consequences; the farmer decides.
- **Scope of this note (explicit).** Austrian farms; **organic (Bio) arable farming**; fertilisation planning, records, N-balances and fertiliser admissibility. In scope: EU/AT organic rules and every **nationwide ÖPUL 2023 measure** that touches fertilisation, records, balances or nutrient inputs (decided per measure in § 12). Only **listed, not analysed**: regional special rules and ÖPUL measures without fertiliser link (§ 14). Association (Verband) standards are voluntary and kept apart (§ 13.4).
- **No completeness guarantee.** This note neither replaces a correct calculation nor the legal text, the Kontrollstelle or the AMA; "not found" means "not found in the text read" (see § 15 for what stayed unverified). **No input (fertiliser, soil improver) is declared admissible here**: admissibility depends on origin, processing, Annex conditions and organic status of the concrete product (§ 13.2).
- **Moved 15 Dec 2026** from the git-ignored reference folder to `docs/research/`, without farm-identifying data; the farmdok exports it refers to stay local.
- **Added 14 Dec 2026:** §§ 12–16 and corrections in §§ 0, 4.2, 4.3, 10.4, 11; § 16 = Cropstar implications. Earlier content kept.
- German terms are in _italics_ on first use. Units: kg N/ha unless noted.

## 0. Source register

| ID | Source | Version read | URL |
|---|---|---|---|
| **NAPV** | _Nitrat-Aktionsprogramm-Verordnung_, BGBl. II Nr. 495/2022 (in force 1 Jan 2023, § 12 Abs. 1) idF BGBl. II Nr. 198/2024 (**issued** 10 Jul 2024) and Nr. 277/2024 (**issued** 15 Oct 2024). _Correction:_ the earlier text said "in force" for the two issue dates; neither amending Verordnung contains its own Inkrafttreten clause (read at RIS BGBl. II 198/2024 and 277/2024), so the entry-into-force date is **not verified** (see § 15). Content: 198/2024 rewrote § 1 Abs. 1 (new Z 10 "letzte Hauptfrucht", Z 11) and § 2 Abs. 1 Z 1 (ban "ab der Ernte der letzten Hauptfrucht – jedenfalls aber nach dem 15. Oktober", exceptions to 31 Oct); 277/2024 inserted § 2 Abs. 1a (districts St. Pölten, St. Pölten Land, Tulln, only to 31 Oct 2024) and § 12 Abs. 3 (Abs. 1a expires with 31 Dec 2024) | RIS "Fassung vom 14.12.2026" (no later amendment listed) | <https://www.ris.bka.gv.at/GeltendeFassung.wxe?Abfrage=Bundesnormen&Gesetzesnummer=20012132> |
| **WRG** | _Wasserrechtsgesetz 1959_, § 32 | RIS "Fassung vom 14.12.2026" | <https://www.ris.bka.gv.at/GeltendeFassung.wxe?Abfrage=Bundesnormen&Gesetzesnummer=10010290> |
| **GSP-AV** | _GAP-Strategieplan-Anwendungsverordnung_, BGBl. II Nr. 403/2022, § 104, § 108, Anlage 2 (GLÖZ) | RIS "Fassung vom 14.12.2026" | <https://www.ris.bka.gv.at/GeltendeFassung.wxe?Abfrage=Bundesnormen&Gesetzesnummer=20012055> |
| **SRL** | _Sonderrichtlinie ÖPUL 2023_ (BMLUK), Stammfassung GZ 2022-0.592.691, 1st change GZ 2024-0.489.174, **2nd change GZ 2026-0.267.890** (applies from 1 Jan 2027, except the PSM item from application year 2026) | consolidated PDF with markers 1a/1b/2, page dated 30 Sep 2026 | page: <https://www.bmluk.gv.at/themen/landwirtschaft/gemeinsame-agrarpolitik-foerderungen/nationaler-strategieplan/foerderinfo/sonderrichtlinien-2023-2027/agrarumweltprogramm-oepul-ab-2023-inklusive-oekoregelungen.html>; PDF: `/dam/jcr:af120840-dd49-47a7-b177-d1543a4861a3/01_SRL_OEPUL_2023_ab 2027_clean.pdf`; Anhänge: `/dam/jcr:18de2812-18b8-4374-b45e-005228dd060d/01_SRL_OEPUL_2023_Anhaenge_ab 2027_clean.pdf` (same host). AMA also hosts a copy: <https://www.ama.at/media/tp2fbtou/srl_oepul_2023_20261001.pdf> (**read in full for the measure texts, 94 pp.; Anhänge PDF read for Annex E, G intro, L**). Version markers (SRL pp. 4, 27): **1a** = 1st change, applies from **1 Jan 2024**; **1b** = 1st change, from **1 Jan 2025**; **2** = 2nd change, from **1 Jan 2027** (PSM item 1.12.1.3 from application year 2026). See § 12.5 |
| **EU-Bio-VO** | Regulation (EU) 2018/848 (organic production), Annex II Part I Nr. 1.9 (soil management and fertilisation) | consolidated version 25 Mar 2025 (latest consolidation listed by the Publications Office when read; text incl. amendment marker ▼M10) | <http://publications.europa.eu/resource/celex/02018R0848-20250325.DEU.xhtml> (EUR-Lex: <https://eur-lex.europa.eu/legal-content/DE/TXT/?uri=CELEX:02018R0848-20250325>); original OJ L 150, 14.6.2018: <https://eur-lex.europa.eu/eli/reg/2018/848/oj/deu> |
| **EU-Bio-DVO** | Implementing Regulation (EU) 2021/1165, **Annex II** (fertilisers, soil improvers, nutrients permitted under Art. 24(1)(b) of 2018/848). Annex I = plant protection substances | consolidated version **1 Jan 2026** (004.001); earlier consolidations 16 Jul 2021, 7 Feb 2023, 15 Nov 2023, 15 Jun 2025 exist, **not diffed** | <http://publications.europa.eu/resource/celex/02021R1165-20260101.DEU.xhtml> (EUR-Lex: <https://eur-lex.europa.eu/legal-content/DE/TXT/?uri=CELEX:02021R1165-20260101>) |
| **EU-QuaDG** | _EU-Qualitätsregelungen-Durchführungsgesetz_, BGBl. I Nr. 130/2015 idF I 78/2017, 257/2021, 139/2024, 50/2025 (Austrian execution of 2018/848) | RIS "Fassung vom 14.12.2026" | <https://www.ris.bka.gv.at/GeltendeFassung.wxe?Abfrage=Bundesnormen&Gesetzesnummer=20009335> |
| **AMA-MB** | AMA ÖPUL-2023 _Informationsblätter_ (Merkblätter) per measure, page <https://www.ama.at/fachliche-informationen/oepul/merkblaetter>. Read: 1B (Stand Okt 2026, 51 pp.), 2 (Stand Apr 2026), 6 (Okt 2026), 7 (Okt 2026), 9 (Okt 2026), Allgemeine Teilnahmebedingungen (Okt 2026). **Legal status:** "Rechtliche Verbindlichkeit und Vollständigkeit kommt allein den einschlägigen Rechtsgrundlagen zu" (AMA Allgemeine Teilnahmebedingungen, p. 2) → **non-binding aid**, the SRL/GSP-AV/EU law prevail | | <https://www.ama.at/media/ubonlpw5/o6_allgemeine_teilnahmebedingungen_2026_10.pdf> |
| **GSP-AV § 16** | Aufbewahrungspflichten (retention) of funding documents | RIS "Fassung vom 14.12.2026" (GSP-AV idF to BGBl. II 309/2026) | see GSP-AV row |
| **BIO-AUSTRIA-PRL** | BIO AUSTRIA _Produktionsrichtlinien_, decision 20 Nov 2025 (**private association standard**, "kein Rechtsanspruch") | read pp. 20–29 (fertilisation) | <https://www.bio-austria.at/app/uploads/2026/07/produktionsrichtlinien-2025november-1web.pdf> |
| **AMA-GWA** | AMA _Informationsblatt_ "ÖPUL 2023 – Vorbeugender Grundwasserschutz – Acker", **Stand April 2026** (legally non-binding) | 17 pp. | <https://www.ama.at/media/tefhuvpq/o6_16_vorbeugender-grundwasserschutz-acker_2026_04.pdf> |
| **AMA-KOND** | AMA _Merkblatt Konditionalität_, **Stand Oktober 2026** (non-binding) | 89 pp. | <https://www.ama.at/media/3mzjooqn/konditionalitaet_merkblatt_2027_01.pdf> |
| **RL-SGD** | BML _Richtlinien für die sachgerechte Düngung im Ackerbau und Grünland_, **8. Auflage, aktualisierte Version 2023, Stand 18 Feb 2025** (186 pp.) | PDF | <https://www.bmluk.gv.at/service/publikationen/landwirtschaft/richtlinien-fuer-die-sachgerechte--duengung-im-ackerbau-und--gruenland.html> |
| **AMA-Vorlagen** | AMA page "ÖPUL: Aufzeichnungsvorlagen" | read 14 Dec 2026 | <https://www.ama.at/fachliche-informationen/oepul/aufzeichnungsvorlagen> |
| **farmdok** | farmdok exports of one farm (_Schlagbezogene Bilanzierung_ 2024–2026, _Pflanzenbaujournal_, _Gesamtbetriebliche Düngeplanung (Ist-Werte)_ 2025–2026), kept locally and never committed | structure only | local |

## 1. Who must record what

### 1.1 Obligations by farm type (NAPV)

| Farm | Whole-farm records (_betriebsbezogene Aufzeichnungen_) | Field-level records (_schlagbezogen_) | Basis |
|---|---|---|---|
| Outside Anlage-5 area, > 15 ha LN (excl. _Almen_/_Gemeinschaftsweiden_) **or** ≥ 2 ha vegetables | **Yes** (§ 8 Abs. 1 Z 1–7) | No | NAPV § 8 Abs. 2 Z 1 |
| Outside Anlage-5 area, ≤ 15 ha LN and < 2 ha vegetables | No | No | NAPV § 8 Abs. 2 Z 1 |
| Any farm with > 90 % _Dauergrünland_ + _Ackerfutter_ of LN | No | No | NAPV § 8 Abs. 2 Z 2 (also § 9 Abs. 5 Z 2) |
| **In Anlage-5 area**, ≥ 5 ha LN **or** ≥ 2 ha vegetables (and < 90 % grassland/Ackerfutter) | **Yes** | – | NAPV § 9 Abs. 5 |
| **In Anlage-5 area**, > 5 ha _Ackerflächen_ **or** > 2 ha vegetables | Yes | **Yes**, for every crop on > 0.3 ha of the farm (§ 9 Abs. 6) incl. N-Saldo | NAPV § 9 Abs. 6 |
| In Anlage-5 area, _Feldmiete_ (field heap of manure) | – | Date of building, field, date of clearing (§ 9 Abs. 7) | NAPV § 9 Abs. 7 |
| ÖPUL "Vorbeugender Grundwasserschutz – Acker" (16) participant | Yes, **all** farm land, §-8-Inhalt | Yes for arable land in the Gebietskulisse (§ 9 Abs. 6 content, electronic) | SRL 2.16 (pp. 74–75); AMA-GWA §§ 4.1–4.2 |

Notes:
- "In Anlage 5" = in a _Katastralgemeinde_ (KG) listed in NAPV Anlage 5 (839 KG rows in the version read: Bgld 121, NÖ 505, OÖ 131, Stmk 63, Wien 19). NAPV § 9 says "in Gebieten gemäß Anlage 5 gelegene Betriebe"; AMA-KOND 4.3.9 reads this as **Betriebssitz** (Hauptbetriebssitz) in such a KG, while the reduced N caps (Anlage 3 Tab. 2) apply to **arable fields** in those KG (NAPV § 9 Abs. 4; AMA-KOND 4.3.9 D). Rule for the app: store both the farm's seat KG and each field's KG.
- "Almen und Gemeinschaftsweiden" never need records (NAPV § 8 Abs. 2 last sentence).
- Inspections: _Gewässeraufsicht_ checks ≥ 1.5 % of farms in Anlage-5 KG and ≥ 1.5 % of other farms (not exempt under § 8 Abs. 2) per Land and year (NAPV § 10 Abs. 1).

### 1.2 Deadlines and retention

| What | Deadline | Retention | Basis |
|---|---|---|---|
| Whole-farm records for year _Y_ | by **31 Jan Y+1** | **7 years** from end of the calendar year; hand over on request | NAPV § 8 Abs. 3 |
| Field-level records (Anlage-5 farms, ÖPUL 16) | **within 14 days** after fertiliser application, sowing, irrigation or harvest | 7 years from end of calendar year | NAPV § 9 Abs. 6; AMA-GWA 4.2 |
| Feldmieten record | within 14 days | 7 years | NAPV § 9 Abs. 7 |
| ÖPUL 16: planned fertilisation (_voraussichtliche Düngeplanung_) | create by **28 Feb** of the year | – | SRL 2.16 (p. 74); AMA-GWA 4.1 |
| ÖPUL 16: whole-farm balance (_betriebliche Düngebilanzierung_) | finish by **31 Jan Y+1** | – | SRL 2.16; AMA-GWA 4.1 |
| _Düngerabgabeverträge_ (manure transfer contracts, needed if storage < required months) | – | 7 years; AMA accepts written form only | NAPV § 6 Abs. 2, § 9 Abs. 3; AMA-KOND p. 8 |

Content of the records:

- **Whole farm (§ 8 Abs. 1):** Z 1 LN and fertilised LN; Z 2 N from _Wirtschaftsdünger_ after Stall-/Lagerverluste that (a) arose, (b) was given to / taken from other farms, (c) was applied; Z 3 N applied from Wirtschaftsdünger (after Stall-/Lager- **and** Ausbringungsverluste), organic and mineral fertiliser, **as _jahreswirksam_ amount**; Z 4 irrigation amount + N in irrigation water; Z 5 N demand of each crop per Ertragslage incl. Vorfrucht N, and area; Z 6 harvest quantity with weighing slips for crops fertilised above Ertragslage "mittel" (not Ackerfutter); Z 7 renewal tillage of buffer strips (§ 5 Abs. 2).
- **Field level (§ 9 Abs. 6 Z 1–6):** field/Schlag name+size+crop; fertiliser type, amount, jahreswirksam N, date; irrigation date/amount/N; sowing and harvest dates and **Ertragslage**; harvest quantity with slips and resulting **N-Entzug** (Anlage 3 Abschn. V); annual **N-Saldo** after harvest (Anlage 3 Abschn. V). Comparable Schläge may be merged.

## 2. Calculation A — whole farm: 170 kg N/ha from Wirtschaftsdünger

**Rule.** Wirtschaftsdünger applied to the soil (including dung dropped by grazing animals) must not exceed **170 kg N per ha and year, after Stall- und Lagerverluste, as average of the farm's whole LN** (NAPV § 7 Abs. 1). N per animal place comes from NAPV Anlage 4 (already net of Stall-/Lagerverluste; RL-SGD calls this _NaL_, "N ab Lager"). The limit is **not** reduced by Ausbringungsverluste.

**Formula**

```
N_Anfall_NaL   = Σ over animal categories (places or Durchschnittsbestand × Anlage-4 value for the manure system)   [kg N/yr]
N_ausgebracht  = N_Anfall_NaL − N_abgegeben + N_übernommen            (§ 8 Abs. 1 Z 2 a–c)                        [kg N/yr]
Ratio          = N_ausgebracht / LN_ha  ≤ 170                          (NAPV § 7: "landwirtschaftlich genutzte Fläche des Betriebes"; how Almen count is only stated for ÖPUL 2, which deducts Alm N pro rata)  [kg N/ha]
```

- Animal numbers: Anlage 4 values are per **place and year** for full-year occupation (Anlage 4 footnote 2: if the real production intensity differs, derive values pro rata). RL-SGD 6.6–6.9 explains the _Durchschnittstierliste_ (average stock; "nährstoffbestimmender Bestand"). eAMA offers the farm-specific average stock (RL-SGD 6.6.2); AMA has an XLSX average-stock calculator ("Listen" page).
- Lab analyses of manure N are for planning only; they do **not** count for the 170 kg limit (RL-SGD 4.2, p. 119).
- ÖPUL 2 ("Einschränkung ertragssteigernder Betriebsmittel") repeats the 170 kg limit as an ÖPUL obligation, with Alm N deducted pro rata (SRL 2.2, p. 48).

**Worked example (invented farm, numbers from NAPV Anlage 4, Gülle system)**

| Category | Places | kg N/place/yr (Anlage 4) | kg N |
|---|---:|---:|---:|
| Milchkühe (7 000 kg Milch) | 15 | 89.7 | 1 345.5 |
| Kalbinnen | 10 | 58.9 | 589.0 |
| Mastschweine ab 32 kg LG | 60 | 7.5 | 450.0 |
| **N_Anfall_NaL** | | | **2 384.5** |
| given away by contract | | | − 400.0 |
| **N_ausgebracht** | | | **1 984.5** |

- LN = 12 ha → 1 984.5 / 12 = **165.4 kg N/ha ≤ 170 ✔** (headroom 170 × 12 − 1 984.5 = 55.5 kg N).
- LN = 11 ha → 180.4 kg N/ha **> 170 ✘** → more area or more transfer (≥ 114.5 kg N) needed.
- Published cross-check: RL-SGD 5.6 (p. 149): 561 kg NaL / 7 ha = 80.1 kg NaL/ha.

## 3. Calculation B — field level: N-Höchstmenge (cap on jahreswirksam N)

**Rule.** Total **jahreswirksam** N from all sources must stay within the cap for the crop and **Ertragslage** (NAPV § 7 Abs. 2, Anlage 3 Abschn. I). In Anlage-5 areas the lower Table 2 applies to arable land (NAPV § 9 Abs. 4).

**Formula (arable land; NAPV Anlage 3 Abschn. I intro)**

```
Cap_field  = Table_value(crop, Ertragslage, area_type)         [kg Njw/ha]  Table 1 (normal) or Table 2 (Anlage 5)
Allowed_N  = Cap_field − Vorfrucht_N (Abschn. III) − Irrigation_N (Abschn. IV, only if ≥ 10 kg N/ha) − [ÖPUL 16: carried N-Saldo, §4]
Applied_N  = Σ mineral N × 1.00  +  Σ organic N_jw
Check      = Applied_N ≤ Allowed_N
```

Vegetables: cap is the "Sollwert je Satz" (Tab. 3) minus **Nmin** (soil sample or calculated, Abschn. II) minus irrigation N; +10 % allowed if a new Nmin sample justifies it and is documented (Anlage 3 Abschn. I Tab. 3 note). Not detailed here.

**Choosing the Ertragslage (Anlage 3 Abschn. I):**
- Based on actual yields, **average of recent years**; if the yield is already foreseeable at the last N application (late-fertilised crops), the corrected yield level may be used.
- Average **Ackerzahl < 30 → "hoch" not allowed**. Records of actual yields of the same/comparable fields must be used if they exist.
- Ranges "niedrig / mittel / hoch 1 / hoch 2 / hoch 3" are yield bands in t/ha (table below). RL-SGD Tab. 26 gives the same idea, with extra criteria (RL-SGD 3.1, p. 58: "hoch" is excluded if > 50 % of the Schlag is _geringwertiges Ackerland_, Ackerzahl or Bodenklimazahl < 30, or nitrate retention very low < 180 mm field capacity).
- Higher-than-mittel fertilisation requires harvest proof (§ 8 Abs. 1 Z 6).

**N caps, abridged (NAPV Anlage 3 Abschn. I; kg Njw/ha; Tab. 1 normal | Tab. 2 Anlage-5 KG)**

| Crop (NAPV label) | niedrig | mittel | hoch 1 | hoch 2 | hoch 3 |
|---|---|---|---|---|---|
| Winterweizen — "Weizen < 14 % RP" (yield t/ha) | < 5 | 5–6 | 6–7.5 | 7.5–9 | > 9 |
| … Tab. 1 \| Tab. 2 | 105 \| 95 | 145 \| 130 | 170 \| 150 | 180 \| 160 | 195 \| 175 |
| Winterweizen — "Weizen ≥ 14 % RP" (t/ha) | < 4 | 4–5.5 | 5.5–6.75 | 6.75–8 | > 8 |
| … Tab. 1 \| Tab. 2 | 105 \| 95 | 145 \| 130 | 170 \| 150 | 180 \| 160 | 195 \| 175 |
| Wintergerste — "Winterfuttergerste" (t/ha) | < 5 | 5–6 | 6–7.5 | 7.5–9 | > 9 |
| … Tab. 1 \| Tab. 2 | 95 \| 80 | 130 \| 110 | 155 \| 135 | 170 \| 145 | 180 \| 155 |
| "Winterbraugerste" (t/ha) | < 4.5 | 4.5–5.5 | 5.5–7 | 7–8.5 | > 8.5 |
| … Tab. 1 \| Tab. 2 | 70 \| 60 | 100 \| 85 | 115 \| 100 | 125 \| 105 | 135 \| 115 |
| Körnermais incl. CCM (t/ha) | < 8.5 | 8.5–10.5 | 10.5–12 | 12–13.5 | > 13.5 |
| … Tab. 1 \| Tab. 2 | 110 \| 100 | 155 \| 140 | 180 \| 160 | 195 \| 175 | 210 \| 190 |
| Körnerraps (Winterraps) (t/ha) | < 3 | 3–3.5 | 3.5–4.25 | 4.25–5 | > 5 |
| … Tab. 1 \| Tab. 2 | 110 \| 100 | 155 \| 140 | 180 \| 160 | 195 \| 175 | 210 \| 190 |
| Zuckerrübe (t/ha) | < 55 | 55–75 | 75–85 | 85–95 | > 95 |
| … Tab. 1 \| Tab. 2 | 110 \| 95 | 155 \| 130 | 180 \| 155 | 195 \| 165 | 210 \| 180 |
| Sonnenblume (t/ha) | < 2 | 2–3 | 3–4 | 4–5 | > 5 |
| … Tab. 1 \| Tab. 2 | 50 \| 40 | 65 \| 55 | 80 \| 70 | 85 \| 75 | 90 \| 80 |
| Sojabohne (also Erbse, Bohne) | **0** (Tab. 1: **60**; Tab. 2: **50**, if not inoculated seed, poor nodulation or first-time cultivation) |||||
| Zwischenfrucht(futter)bau | with legumes 40 \| 30; without legumes 80 \| 70 (N on unused catch crops counts fully toward the following crop) |||||
| _Grünbrache_ / Stilllegung | 0 |||||

Not-listed crops: values from "einschlägiger Fachliteratur"; in Anlage-5 areas reduced by 10 % (wheat, maize, rape) or 15 % (others) (Tab. 2 note). Further crops (Roggen, Triticale, Hafer, Kartoffel, Ölkürbis, grassland in Abschn. VI …) are in the same Anlage; AMA publishes a list of recommendations for all INVEKOS crops (RL-SGD p. 57 — list **not found** online, see § 11).

**Vorfruchtwirkung (NAPV Anlage 3 Abschn. III Tab. 1, kg N/ha, fixed values — the legal values; RL-SGD Tab. 73 gives ranges for planning, and says the legal values must be deducted)**

| Previous crop / residue | kg N/ha |
|---|---:|
| Rübenblatt, Rapsstroh, Sojabohne | 0 |
| Ölkürbis | 10 |
| Ackerbohne, Körnererbse | 20 |
| Genutzte Zwischenfrucht > 60 % Leguminosen | 10 |
| Futterleguminosen einjährig: 10–60 % Leg. (Wechselwiese) 0; > 60 % (Klee/Kleegras) 20 | 0 / 20 |
| Futterleguminosen mehrjährig: 10–60 % 30; > 60 % 40 | 30 / 40 |
| Luzerne Futternutzung ein-/mehrjährig: < 6 t TM/ha 20; > 6 t TM/ha 40 | 20 / 40 |
| Ungenutzte Zwischenfrucht > 60 % Leg. | 20 |
| Ungenutzte Grünbrache einjährig: < 10 % Leg. 0; 10–60 % 20; > 60 % 40 | 0 / 20 / 40 |
| Ungenutzte Grünbrache mehrjährig: < 10 % 0; 10–60 % 30; > 60 % 60 | 0 / 30 / 60 |
| Luzerne als Grünbrache: < 6 t TM/ha 60; > 6 t TM/ha 110 | 60 / 110 |

Vegetable predecessors: Abschn. II Tab. 1 (Mindestvorrat + Nachlieferung), halved for crops harvested the following year.

**Irrigation N (Anlage 3 Abschn. IV):** deduct only if ≥ 10 kg N/ha.

```
N_irrig [kg N/ha] = (NO3 [mg/l] / 4.43) × (Bewässerungsmenge [mm] / 100)
```

(formula is an image in the RIS text, read from the image; RL-SGD Tab. 32 tabulates the same, e.g. 100 mg NO3/l × 100 mm = 23 kg N/ha). Measure nitrate at least yearly (test strips allowed).

**Worked example B (invented field; Winterweizen < 14 % RP; expected 8 t/ha; Vorfrucht Körnererbse)**

1. Ertragslage: 8 t/ha is in 7.5–9 → **hoch 2**. (Check Ackerzahl ≥ 30; else "hoch" is not allowed.)
2. Cap: Table 1 → **180**; Table 2 (field in Anlage-5 KG) → **160** kg Njw/ha.
3. Vorfrucht Körnererbse → − 20 → **Allowed_N = 160** (normal) or **140** (Anlage 5).
4. Plan (Anlage-5 field): 25 m³/ha Rindergülle from the 7 000 kg-Milchkuh stall of Example A.
   - Milchkuh (7 000 kg), Gülle: 11.7 m³ per place per 6 months (NAPV Anlage 1) → 23.4 m³/yr; NaL 89.7 kg → **3.83 kg NaL/m³**.
   - Ausbringungsverlust 13 % → Nff = 3.83 × 0.87 = 3.34 kg/m³; Jahreswirksamkeit Rindergülle 0.7 (§ 1 Abs. 2 Z 14) → **Njw = 2.33 kg/m³**.
   - 25 m³/ha × 2.33 = **58.4 kg Njw/ha**; remaining room for mineral N: 140 − 58.4 = **81.6 kg N/ha** (160 → 101.6 outside Anlage 5).
5. Gabenteilung (§ 3 Abs. 1): split if the gift contains > 100 kg of Nitrat-/Ammonium-/Carbamid-N after Stall-/Lagerverluste. Slurry: 25 m³ × 3.83 = 95.8 kg N, NH4 share 50 % (Anlage 2) = 47.9 kg → no split. A mineral gift of 101.6 kg N would need splitting.
6. If the farmer enters more than _Allowed_N_, show "over by X kg" and the legal consequence (§ 7 Abs. 2 violation); do not propose a rate.

**Related caps and rules the app can warn about (briefly)**

| Rule | Value | Basis |
|---|---|---|
| Autumn cap for readily soluble N (after harvest of last main crop until 31 Oct; grassland/Ackerfutter 1 Oct–29 Nov; thawed soils after the ban) | **60 kg N/ha** after Stall-/Lagerverluste | NAPV § 7 Abs. 3 |
| Ban on _leichtlösliche_ N (mineral, Gülle, Jauche …) on arable land | from harvest of last main crop, at the latest after **15 Oct**; until 31 Oct allowed on rape, barley, catch crops sown by 15 Oct (and some vegetables/strawberries) | NAPV § 2 Abs. 1 Z 1 |
| Ban on _langsam lösliche_ N (Festmist, Kompost …) | from **30 Nov** | § 2 Abs. 1 Z 2 |
| Ban ends | **15 Feb**; **1 Feb** for crops with early N demand (Durum, rape, barley) and crops under fleece/foil | § 2 Abs. 1 Z 3 |
| Grassland/Ackerfutter | no N 30 Nov–15 Feb | § 2 Abs. 2 |
| Frozen, waterlogged, flooded, snow-covered soil (< half of Schlag snow-free) | no N | § 4 |
| Incorporation of Gülle etc. on bare soil | ideally within 4 h, completed within 12 h | § 3 Abs. 3 |
| Slope > 10 % within 20 m of water | split gifts > 100 kg N; ≤ 100 kg N before sowing; extra erosion measures for beans, potato, maize, pumpkin, beet, soy, sunflower, sorghum | § 3 Abs. 4–7 |
| Distance to water | 3 m permanently vegetated strip; no fertiliser 20 m (standing) / 10 m (flowing), reducible to 10 / 3–5 m under slope/vegetation conditions | § 5 |
| Storage | ≥ 6 months (≥ 2 months with documented transfer); Anlage-5 farms with pig N > 100 kg, or > 1 000 kg liquid N and > 60 % maize / no land / > 250 kg N/ha: 10 months (≥ 6 with contracts) | § 6 Abs. 2, § 9 Abs. 1–3 |
| Feldmiete | > 5 days only under conditions (25 m to water, 1 year pause, cleared after ≤ 8 months, …) | § 6 Abs. 7 |

Stricter rules in _Schutz- und Schongebiete_ (WRG §§ 34, 35) and regional programmes remain untouched (§ 2 Abs. 4, § 7 Abs. 4).

## 4. Calculation C — field-level N-Saldo (NAPV) and ÖPUL "Grundwasserschutz"

### 4.1 N-Saldo per NAPV (Anlage 3 Abschn. V, referenced by § 9 Abs. 6 Z 5–6)

Schema of Tab. 3 "Bilanzierung" (both "am Schlag" kg N and "pro ha" kg N/ha): **Ø Vorfruchtwirkung + Summe N aus aktiver Düngung = Summe N-Zufuhr; − Entzug durch Ernte; = N-Saldo.**

```
Entzug  [kg N/ha] = Ertrag_actual [t/ha] × Entzugsfaktor [kg N/t]            (Abschn. V Tab. 1; wheat and malting barley: Tab. 2 by RP and Kornfeuchte)
Zufuhr  [kg N/ha] = Vorfruchtwirkung (Abschn. III) + aktive Düngung Njw (+ Beregnungs-N, Abschn. IV)
Saldo   [kg N/ha] = Zufuhr − Entzug
Saldo_Schlag [kg N] = Saldo × Schlag-Fläche [ha]
```

Crops **not** in Tab. 1/2: compare the applied amount with the **cap for the achieved Ertragslage** (Abschn. I), considering Vorfrucht, Nmin (vegetables) and irrigation N (Abschn. V para. 2). NAPV states **no limit** for the Saldo — it only has to be recorded. The consequence comes from ÖPUL (§ 4.2).

**Entzugsfaktoren, abridged (Anlage 3 Abschn. V Tab. 1; kg N/t harvested product)**

| Crop | kg N/t | Note |
|---|---:|---|
| Weizen | Tab. 2 col. 1 | by Rohprotein (% TM) and Kornfeuchte (%), e.g. RP 13.5 %, 14 % moisture → **20.4** |
| Braugerste | Tab. 2 col. 2 | e.g. RP 11.0 %, 13 % → 15.3 |
| Wintergerste, Triticale, Sommerfuttergerste | 18 | |
| Roggen, Hafer | 16 | |
| Durum 23, Dinkel 24 | | |
| Körnermais/CCM | 13 (niedrig); 12.5 (mittel–hoch 1); 12 (hoch 2); 11.5 (hoch 3, 13.5–15 t); 11 (hoch 3, > 15 t) | factor depends on Ertragslage |
| Silomais TM 10; FM 4 | | |
| Zuckerrübe | 1.8 | |
| Körnerraps | 33 | |
| Sonnenblume | 26 | |
| Sojabohne | 55 | but see ÖPUL rule for Körnerleguminosen below |
| Körnererbse 32, Ackerbohne 42 | | |
| Feldfutter kleebetont 4; gräserbetont / gräserrein 17 | | |

Table 2 (abridged: wheat, Kornfeuchte 12 / 13 / 14 / 15 / 16 %): RP 11 % → 17.0 / 16.8 / 16.6 / 16.4 / 16.2; RP 12 % → 18.5 / 18.3 / 18.1 / 17.9 / 17.7; RP 13 % → 20.1 / 19.8 / 19.6 / 19.4 / 19.2; RP 14 % → 21.6 / 21.4 / 21.1 / 20.9 / 20.6. Full table (RP 11–22 %) in the Anlage; RL-SGD Tab. 87/88 repeat it. RL-SGD gives the underlying formula: `kg N/t = RP% / 5.7 × (100 − Feuchte%) / 10` for wheat, `/ 6.25` for barley and maize (RL-SGD p. 159; example 7 t, 14.2 %, RP 13.5 % → 20.30 kg N/t → 142 kg N/ha).

### 4.2 ÖPUL measure 16 "Vorbeugender Grundwasserschutz – Acker" (SRL 2.16; AMA-GWA)

**Who / where.** Arable land in the _Gebietskulisse_ (SRL Annex G, by KG; BGLD, KTN, NÖ, OÖ, STMK, Wien; enlarged from application year 2025); ≥ 2 ha in the first year; must also take part in measure 6 (Zwischenfruchtanbau) or 7 (System Immergrün). Contract runs to 31 Dec 2028 (AMA-GWA 3.1–3.3). Premium 54 €/ha base + 60 €/ha for the first 10 ha for education duties (SRL p. 77).

**Duties relevant to the app**

| Duty | Content | Source |
|---|---|---|
| Records | whole-farm § 8 records for **all** farm land; field-level § 9 Abs. 6 records for arable land in the area; **electronic**; crops ≤ 0.3 ha exempt; comparable fields may be merged | SRL 2.16 pp. 74; AMA-GWA 4.1–4.2 |
| Timing | planned fertilisation by 28 Feb; final balance by 31 Jan Y+1; field entries within 14 days | same |
| N-Saldo carry-over | see formula below | SRL 2.16 p. 74; AMA-GWA 4.3 |
| Autumn follow-up | Saldo > 30 kg N/ha, or > 0.3 ha vegetables/pumpkin as predecessor, or break of Ackerfutter/fallow before 15 Nov ⇒ sow the next crop or a catch crop (measure 6/7) by **15 Nov** (not for crops harvested after 30 Sep, but still for Ackerfutter break) | SRL p. 74–75; AMA-GWA 4.3 |
| Education | ≥ **10 h** course by **31 Dec 2026**, plus a one-off farm water-protection concept by then | SRL p. 75; AMA-GWA 4.4 |
| Soil samples | ≥ **1 sample per started 5 ha** arable land in the area (basis: Mehrfachantrag 2026) by **31 Dec 2026**; accredited lab; N (Nmin or nachlieferbarer N), P, K, pH, humus; results entered in AMA database (INVEKOS-GIS); samples since 1 Jan 2022 count | SRL p. 75; AMA-GWA 4.5 |
| Plant protection | ban of dimethachlor, metazachlor, S-metolachlor, terbuthylazine (and bentazon if re-approved) on sorghum, maize, rape, soy, sugar beet | SRL p. 75; AMA-GWA 4.6 |
| Upper Austria extras | no readily soluble N from 15 Oct to 15 Feb (maize: to 21 Mar); split gifts > **80** kg N; no catch-crop variant 3 | SRL p. 75; AMA-GWA 4.7 |
| Options | _auswaschungsgefährdete Ackerflächen_ (Ackerzahl ≤ 40; no fertiliser, 540 €/ha, up to 20 % of the arable land), Vienna humus option, pig-feeding option, **Cultan option from 2025** (at least one fertiliser gift as ammonium depot by Cultan nail-wheel injection; field record of product, amount, date). **Bio caveat:** whether a Cultan product is admissible on an organic farm is **not verified**; mineral N fertilisers are prohibited in organic production (Reg. 2018/848 Annex II Part I Nr. 1.9.8, § 13.2) | SRL 2.16 pp. 75–77 |
| Combination with Bio | base premium is **only 50 %** if measure 16 is combined with 1B (or 2); the PSM supplements are not combinable with 1B (SRL 2.16; Annex L notes) | SRL 2.16 pp. 76–77 |

AMA says explicitly: no AMA record template exists for measure 16 because the records "sind elektronisch zu führen" (AMA-Vorlagen). The records must be given to the BMLUK "im Bedarfsfall" (SRL p. 74).

**N-Saldo carry-over (application year 2025 onwards; AMA-GWA 4.3, SRL p. 74)**

```
Saldo_prev  = Zufuhr_prev − Entzug_prev                                   [kg N/ha]  (§ 4.1)
if Saldo_prev ≤ 20:            carry = 0                                   (until application year 2024: threshold 10)
else:                          carry = min(Saldo_prev, 100) × f            f = 0.80 in "Trockengebiet", 0.60 elsewhere (see below)
Düngung_next reduced by carry                                               (carry counts as N-Zufuhr of the next crop — inferred from the AMA-GWA catch-crop example: 12 + 50 − 70 = −8)
Allowed_N_next = Cap_next − Vorfrucht_next − carry
```

- **f = 0.80**: _nördliches und mittleres Burgenland, östliches Niederösterreich inkl. Tullnerfeld, Wien_. **f = 0.60**: all other areas of Annex G (SRL p. 74). The farmdok footnote names these "Trockengebiet" / "Feuchtgebiet".
- Applies also after crop failure (hail, drought; cap 100 kg N/ha before f) and to harvested catch crops (Saldo per crop; reduction factor once between two main crops); N applied to **unused** catch crops is carried **in full** (no f) and may not exceed what the following crop could still receive (AMA-GWA 4.3 incl. example: carry 25, soy demand 60 → catch crop ≤ 35 kg N).
- **Körnerleguminosen** (soy, pea, bean) and **Ackerfutter**: the Saldo uses the **N demand of the crop** (e.g. 0 or 50/60 for soy), **not** yield × 55 kg N/t (AMA-GWA 4.3, p. 4–5). Vorfruchtwirkungen are still given to the following crop.
- Negative Saldo is not carried (RL-SGD p. 158; consistent with the thresholds above).

**Worked example C (invented; eastern NÖ, so f = 0.80; Anlage-5 caps Table 2)**

*Crop 1 — Körnermais, Vorfrucht Ackerbohne*

| Step | Value |
|---|---|
| Ertrag (weighing slips) | 9.0 t/ha → Ertragslage mittel (8.5–10.5) |
| Cap (Tab. 2, mittel) | 140 |
| Vorfruchtwirkung Ackerbohne (Abschn. III) | 20 |
| Allowed_N = 140 − 20 | 120 |
| Düngung applied (Njw) | 120 |
| Zufuhr = 20 + 120 | 140 |
| Entzug = 9.0 × 12.5 kg N/t | 112.5 |
| **Saldo** | **+ 27.5 kg N/ha** (> 20 → carry; < 30 → no autumn duty) |
| **carry** = min(27.5, 100) × 0.8 | **22.0 kg N/ha** to the next crop |

*Variant:* 7.0 t/ha (Ertragslage niedrig → 13 kg N/t): Entzug 91 → Saldo +49 (> 30 → catch crop / next crop by 15 Nov) → carry 39.2.

*Crop 2 — Winterweizen < 14 % RP, expected 6.5 t/ha (hoch 1)*

| Step | Value |
|---|---|
| Cap (Tab. 2, hoch 1) | 150 |
| Vorfrucht Körnermais (not in Tab. III) | 0 |
| carry from crop 1 | 22.0 |
| Allowed_N = 150 − 0 − 22.0 | 128 |
| Düngung applied | 128 |
| Zufuhr = 22.0 + 0 + 128 | 150 |
| Entzug = 6.5 t × 18.9 (RP 12.5 %, 14 % moisture, Tab. 2) | 122.9 |
| Saldo | + 27.2 → next carry 0.8 × 27.2 = 21.7 |

Whole-field value: Saldo × area (e.g. 27.2 kg/ha × 4.00 ha = 108.8 kg N/Schlag).

Published worked examples to cite instead of copying: AMA-GWA 4.3 (Eferdinger Becken, Südburgenland, Tullnerfeld, Zollfeld) and RL-SGD 6.5 (Beispiele A/B, with an additional recommended factor 0–1 from rainfall and field capacity — a planning aid, **not** the ÖPUL factor).

### 4.3 Other ÖPUL measures with fertiliser duties (summary — full catalogue and decisions in § 12)

| Measure | Fertiliser content | Source |
|---|---|---|
| 2 Einschränkung ertragssteigernder Betriebsmittel | **Corrected 14 Dec 2026** (earlier text "own/purchased Wirtschaftsdünger and compost allowed" was imprecise): requires participation in **1A**; no _betriebsfremde_ N-containing fertiliser on **all** farm land; allowed: farm-external Wirtschaftsdünger (Mist, Jauche, Gülle), compost permitted under Reg. 2018/848, and take-back of biogas slurry **only** after sending Gülle to a biogas plant; ≤ 170 kg N/ha from animal husbandry **after Stall-/Lagerverluste** on all LN (Alm N deducted pro rata); 3 h N-course by 31 Dec 2025. **Farm-level exclusion with 1B except for Bio-_Teilbetriebe_** (SRL p. 18) → normally **not applicable to a fully organic farm** | SRL 2.2 pp. 48–49, p. 18; AMA-MB 2 (Apr 2026) §§ 3–5 |
| 6 / 7 Begrünung (Zwischenfrucht / Immergrün) | no **mineral** N on catch crops from sowing to end of greening period (measure 7: until end of the NAPV ban period **of the following year**); no combined fertilising at sowing; mineral basic fertilisers without N, Wirtschaftsdünger and secondary raw materials (e.g. Carbokalk) stay allowed "im Rahmen der gesetzlichen Vorgaben" (AMA-MB 7 § 5.2.2). 6 and 7 are mutually exclusive | SRL 2.6 p. 54, 2.7 pp. 57–58; AMA-MB 6 § 5.3, 7 § 5.2.2 |
| 9 Bodennahe Ausbringung flüssiger Wirtschaftsdünger | record of amount/date/technique; funded ≤ 50 m³/ha on "düngungswürdige" area = area with N demand per NAPV | SRL 2.9 pp. 61, 63 |
| 24 Wasserrahmenrichtlinie – Landwirtschaft | Graz–Bad Radkersburg: N caps by Düngeklasse and records per _Grundwasserschutzprogramm Graz bis Bad Radkersburg 2018_ (**regional**, § 14) | SRL 2.24 p. 93 |
| 17 Humuserhalt auf umbruchsfähigem Grünland | grassland only; soil samples and course content "Düngeplanung" (SRL 2.17 p. 78); no arable duty → § 12 | SRL 2.17 |

## 5. Wirtschaftsdünger N pipeline — reference values

```
brutto N (per place)   --Stall-/Lagerverlust-->   NaL   --Ausbringungsverlust-->   Nff   --Jahreswirksamkeit-->   Njw
```

| Step | Name | Used for | Source |
|---|---|---|---|
| NaL | N ab Lager (after Stall-/Lagerverluste) | 170 kg limit; § 8 Z 2; Gabenteilung (> 100 kg NH4/NO3/amide-N) | NAPV Anlage 4 (values per place); losses in RL-SGD Tab. 63 |
| Nff | N feldfallend (after Ausbringungsverluste) | WRG § 32 Abs. 2 lit. f thresholds; AMA-KOND records | NAPV § 1 Abs. 2 Z 14; RL-SGD 4.2 |
| Njw | N jahreswirksam | all N caps, § 8 Z 3, § 9 Abs. 6, Saldo | NAPV § 1 Abs. 2 Z 14 |

**Factors**

| Wirtschaftsdünger | Stall-/Lagerverlust (RL-SGD Tab. 63) | Ausbringungsverlust (NAPV § 1 Z 14) | Jahreswirksamkeit (NAPV § 1 Z 14) | NH4-N share (NAPV Anlage 2) |
|---|---|---|---|---|
| Stallmist | Rinder 30 %, Schweine 35 %, Pferde 30 %, Schafe/Ziegen 45 % | 9 % | 0.5 | 15 % |
| Rottemist | – | 9 % | 0.3 | 5 % |
| Kompost (Stallmistkompost) | – | 9 % | 0.1 | < 1 % |
| Rinderjauche | 30 % (Mist-Jauche system) | 13 % | 1.0 | 90 % |
| Rindergülle | 15 % | 13 % | 0.7 | 50 % |
| Schweinegülle | 30 % | 13 % | 0.8 | 65 % |
| Hühnergülle / Legehennen | 30 % | 13 % | 0.85 | 60 % (Legehühnergülle, verdünnter Kot), 30 % (Legehühner-Frischkot) |
| Biogasgülle / Gärrückstände | – | 13 % | as dominant animal source | as dominant animal source |
| Mineral N | – | 0 % | 1.0 (100 %) | – |
| Klärschlamm | – | – | < 15 % TM as Rindergülle; > 15 % TM as Stallmist | – |

NAPV Anlage 4 (net of Stall-/Lagerverluste, kg N per place and year), selection:

| Category | Gülle | Mist (Mist-Jauche) | Jauche | Tiefstallmist |
|---|---:|---:|---:|---:|
| Milchkuh 5 000 kg / 7 000 kg / > 10 000 kg | 74.4 / 89.7 / 112.6 | 40.9 / 49.3 / 61.9 | 20.4 / 24.6 / 30.9 | 61.3 / 73.9 / 92.8 |
| Jungvieh 1–2 Jahre | 45.6 | 18.8 | 18.7 | 37.5 |
| Kalbinnen | 58.9 | 24.3 | 24.2 | 48.5 |
| Mastschweine ab 32 kg (standard / N-reduced) | 7.5 / 6.9 | 4.6 / 4.2 | 2.3 / 2.1 | 7.0 / 6.4 |
| Zuchtschweine (standard) | 14.4 | 8.9 | 4.5 | 13.4 |
| Legehennen, Hähne | 0.51 | | | 0.43 |
| Mastküken | | | | 0.17 |
| Pferd (> 500 kg, > 3 Jahre) | | | | 36.8 |
| Mutterschaf | | | | 7.7 |

Other imports (compost, digestate, organic commercial fertilisers) are mapped to a Wirtschaftsdünger class by ammonium share/dry matter (RL-SGD Tab. 69 and para. after it; NAPV § 1 Z 14 for sludge/biogas).

**Wirtschaftsdünger volumes** (storage planning only): NAPV Anlage 1, m³ per place per **6 months**.

## 6. Areas with intensified action (Anlage 5)

- **What:** list of KG (KG-Nr., name, municipality, district, Land) "Gebiete mit verstärkten Aktionen gemäß Art. 5 Abs. 5 der Richtlinie 91/676/EWG" (NAPV Anlage 5). Districts: Bgld (Eisenstadt, Eisenstadt-Umgebung, Mattersburg, Neusiedl, Oberpullendorf, Rust), NÖ (Bruck/Leitha, Gänserndorf, Hollabrunn, Horn, Korneuburg, Krems-Land, Mistelbach, Tulln, Wiener Neustadt-Land), OÖ (Gmunden, Kirchdorf, Linz, Linz-Land, Steyr, Steyr-Land, Wels-Land), Stmk (Leibnitz, Südoststeiermark), Wien.
- **Consequences (NAPV § 9):** lower caps for arable land (Tab. 2); 10-month storage in some cases; records for farms ≥ 5 ha; **field-level crop records incl. N-Saldo**; Feldmieten records.
- **Nmin sampling:** the NAPV makes Nmin **mandatory only for vegetables** (Anlage 3 Abschn. II); for arable crops Nmin is an optional planning method (RL-SGD 3.3.1.3). ÖPUL 16 requires one soil sample per 5 ha once (SRL p. 75), see § 4.2. There is **no NAPV rule with a "permitted surplus"** (zulässiger Überschuss); the Saldo is recorded and ÖPUL carries >20 kg N/ha forward.
- **ÖPUL area (Annex G)** is a different, KG-based list (SRL Annexes pp. 38–45, change at application year 2025); do not conflate it with Anlage 5.
- Whether a given KG is covered must be looked up per field KG; both lists are data (§ 10.3).

## 7. How the BML Richtlinien relate to the NAPV

| Topic | NAPV (binding) | RL-SGD 8. Aufl. (basis, "technical standard") |
|---|---|---|
| N caps | Anlage 3 Abschn. I Tab. 1/2 | Tab. 31 gives mid-yield **recommendation ranges** (e.g. wheat 110–130, maize 120–140, soy 0–60, rape 120–140), Tab. 33 gives ± % adjustments for yield level (niedrig −25 %, mittel 0, hoch 1 +20 %, hoch 2 +30 %, hoch 3 +40 %), soil depth, soil weight, N-mineralisation, water, stones; sum of surcharges ≤ 50 %; the result must still stay under the NAPV cap (RL-SGD p. 74). |
| Ertragslage bands | Anlage 3 Abschn. I | Tab. 26 (RL-SGD pp. 59–60) — **differs for some crops** (e.g. Durum: RL < 3.75 / 3.75–5.0 / 5.0–6.25 / 6.25–7.5 / > 7.5 vs NAPV < 4 / 4–5.25 / 5.25–6.5 / 6.5–7.75 / > 7.75). For legal checks use the NAPV bands. |
| Vorfrucht N | Anlage 3 Abschn. III (single values) | Tab. 73 (ranges; "Stickstoffgabe muss um die in der NAPV vorgeschriebenen Werte reduziert werden") |
| Entzug | Anlage 3 Abschn. V | Tab. 86–88 (same values) |
| N per animal place | Anlage 4 (NaL) | Tab. 64 (NaL), 65 (Nff), 63 (loss %), 67 (Jahreswirksamkeit), 66 (NH4 share) |
| Nmin → Düngebedarf | Anlage 3 Abschn. II (vegetables) | 3.3.1.3: wheat/maize Nmin method; `N-Bedarf = Empfehlung − (Nmin − 40)`; lab conversion 6.4: NO3 mg/100 g × 0.226 = N; ×52.5 = kg N/ha per 30 cm layer |
| P, K | – (GSP-AV GLÖZ rule only) | 3.4 (Gehaltsklassen, Tab. 14/16/41–45) |
| Düngeplan | – | chapter 5, example 5.2–5.6 |

Important: RL-SGD is the guideline that law **points to** (NAPV Abschn. II footnote for vegetables; GSP-AV GLÖZ 10 for P; SRL 2.16 for soil-sample methods). It states the data base "als Grundlage für gesetzliche Normen" (foreword). The numbering of the example tables inside RL-SGD 5.4 (p. 147) is outdated (it cites "Tabelle 61/62/65/71/72"); the real tables are Tab. 63/64/65/67/73 as used above.

## 8. Other legal hooks

| Topic | Rule | Source |
|---|---|---|
| **Wasserrecht § 32 Abs. 2 lit. f WRG** | Permit needed for applying _Handelsdünger, Klärschlamm, Kompost_ or other waste fertilisers (not on _Gartenbauflächen_) if the gift exceeds **175 kg N/ha·yr** without green cover, **210 kg N/ha·yr** on land with green cover (incl. Dauergrünland) or **N-demanding crop rotation**. Wirtschaftsdünger counts with its **feldfallend** (Nff) amount as allowed by the NAPV. | WRG § 32 Abs. 2 lit. f; NAPV § 7 Abs. 4; AMA-KOND 4.3.2 (table); RL-SGD 3.3, 4.2 |
| Reading of "per ha" | WRG text says "je Hektar und Jahr"; RL-SGD 5.6 applies 175/210 as farm-average Nff. AMA-KOND says the limits can be exceeded with a prior permit and proven higher demand. The WRG permit duty itself has "keine Konditionalitäts-Relevanz" (AMA-KOND). | AMA-KOND p. 27; **interpretation not verified** |
| **Konditionalität** | NAPV is the cross-compliance requirement "GAB 2"/"NIT" in the AMA terminology; AMA (not the water authority) checks GAB 1–4 and 7–8 (GSP-AV § 104 Abs. 1 Z 1 a). Records and retention periods follow NAPV (7 years; AMA-KOND 4.3.7). AMA-KOND chapter 4.3 mirrors NAPV; "Kürzungen" apply to violations. | GSP-AV § 104; AMA-KOND 4.3, p. 8 |
| **GLÖZ 4** buffer strips | ≥ 10 m (standing) / 5 m (flowing water) permanently vegetated; no tillage, no fertiliser/pesticide, no grassland break (stricter than NAPV 3 m) | GSP-AV Anlage 2 GLÖZ 4; AMA-KOND 4.1.4 (p. 14) |
| **GLÖZ 5** | no soil tillage on frozen/water-saturated/flooded/snow soil; erosion measures on ≥ 0.75 ha with > 10 % slope | GSP-AV Anlage 2 GLÖZ 5 |
| **Phosphorus (GLÖZ 10 in the numbering of GSP-AV Anlage 2)** | P fertiliser according to RL-SGD; no mineral P → deemed fulfilled when NAPV is met for Wirtschaftsdünger; **mineral P2O5 > 100 kg/ha on top of Wirtschaftsdünger ⇒ soil test (≤ 5 years old) and documentation** | GSP-AV Anlage 2 (last item); AMA-KOND p. 24 |
| Ammonia | incorporation duty (§ 3 Abs. 3) refers to _Emissionsgesetz Luft 2018_ for stricter rules; not analysed | NAPV § 3 Abs. 3 |
| Regional | OÖ extras inside measure 16 (see § 4.2); Graz–Bad Radkersburg programme (SRL 2.24); _Schongebiete_ (WRG §§ 34, 35) can be stricter | SRL; NAPV § 2 Abs. 4. Other Länder's Schongebiet ordinances **not researched** |

## 9. Existing tools and explanations (link, do not duplicate)

| Tool / page | Owner | Covers | Type |
|---|---|---|---|
| NAPV consolidated text (RIS) | BKA | legal text | **primary** |
| Richtlinien für die sachgerechte Düngung (PDF) | BML | tables, Düngeplan example (ch. 5), Saldo example (6.5), Nmin conversions | **primary** (guideline) |
| AMA Informationsblatt GWA (April 2026) + Merkblatt Konditionalität (Okt. 2026) | AMA | ÖPUL 16 duties, carry-over examples; NAPV summary for inspections | **primary** (non-binding) |
| AMA "Formular zur Berechnung des durchschnittlichen Tierbestandes" (XLSX, "Listen" page <https://www.ama.at/fachliche-informationen/oepul/listen>) | AMA | average animal stock | primary |
| **LK-Düngerrechner ab 2023** (XLSX/XLS, version 2 Jun 2026; sheets: Betrieb, N_Bedarf, Tiere, Hofdung, Organ. Dünger, Handelsdünger, Beregnung, Ertragsdokumentation, Ergebnis, WD-Vertrag, System Immergrün, Düngeplanung, …) <https://noe.lko.at/lk-düngerrechner+2400+3850880> | LK NÖ (all LK) | **whole-farm** documentation per NAPV; sheet structure is a good checklist of required inputs. The page says it is **not** the tool for field-level plans/records of ÖPUL 16 or Anlage-5 areas. | secondary |
| **ÖDüPlan Plus** (online; <https://www.bwsb.at/aufzeichnungsprogramme+2400++1783344+5491>, login <https://www.oedueplanplus.at/login>), licence 220 € for the whole ÖPUL 2023 period; eAMA area import | Boden.Wasser.Schutz.Beratung (OÖ) | field-level planning and records for ÖPUL 16 / Anlage-5 | secondary (commercial) |
| LK NÖ "Düngeverbotszeiträume und Stickstoffobergrenzen beachten!" (11 Nov 2026) | LK NÖ | ban periods, OÖ GWA specifics; names NAPV as "GAB 2" | secondary |
| LK Excel "Düngeobergrenzen Feldgemüse" | LK NÖ | vegetable caps | secondary (same page as Düngerrechner) |
| BWSB "Nitrat-Aktionsprogramm-Verordnung" and Nitratinformationsdienst | BWSB | background, Nmin information service | secondary |

## 10. Implications for Cropstar

Descriptive only. Cropstar never recommends a rate; it shows cap, remaining room, carry-over and consequence, and the farmer decides.

### 10.1 Data to capture

**Per farm and year (Erntejahr)**

| Input | Why | Basis |
|---|---|---|
| Farm seat KG; whether in Anlage 5; ÖPUL 16 participation (+ region f = 0.8/0.6, OÖ flag, options) | decides which duties apply | NAPV § 9; SRL 2.16 |
| LN total, Alm/Gemeinschaftsweide area, vegetable area, grassland + Ackerfutter share | thresholds (15 ha / 5 ha / 2 ha / 90 %) | NAPV § 8 Abs. 2, § 9 Abs. 5–6 |
| Animal places or Durchschnittsbestand per Anlage-4 category and manure system | NaL | NAPV Anlage 4, § 7 |
| Wirtschaftsdünger given away / taken over (partner, amount, N, contract file) | § 8 Z 2 b, 7-year proof | NAPV § 6 Abs. 2 |
| Storage capacity per manure type | storage warning | NAPV § 6, § 9 |
| Irrigation water nitrate (mg/l) at least yearly | irrigation N | NAPV Anlage 3 Abschn. IV |
| Education hours, soil samples (count, date, lab) | ÖPUL 16 checklist | SRL p. 75 |

**Per field (Feldstück/Schlag) and crop**

| Input | Why |
|---|---|
| Field KG, area, Ackerzahl (or Bodenklimazahl) | Anlage-5 lookup; "hoch" blocked if < 30 |
| Crop (+ variant: Weizen RP class, Braugerste, Körnermais Ertragslage, Leguminosenanteil for Futter/Brache), main/second crop, catch crop used/unused and its legume share | cap row, Entzug factor, Vorfrucht |
| Sowing and harvest date | § 9 Abs. 6 Z 4 |
| Ertragslage (chosen, with justification: multi-year yields) | cap column |
| Fertiliser events: date, product, amount, N form (min/org type), total N, NH4 share, N_jw; irrigation date/mm | § 9 Abs. 6 Z 2–3; Gabenteilung; autumn 60 kg |
| Harvest amount (t/ha or m³), moisture, Rohprotein (wheat, malting barley), weighing slip (file) | Entzug, Z 5 |
| Nmin result (vegetables mandatory, other crops optional) | cap reduction |
| Soil sample P/K (for the P rule) | GLÖZ P > 100 kg P2O5 |

### 10.2 Outputs the law requires (or inspectors ask for)

| Output | Required by | Notes |
|---|---|---|
| **Gesamtbetriebliche Stickstoffdokumentation** (§ 8 Abs. 1 content) per year, finished by 31 Jan | NAPV § 8; ÖPUL 16 | includes the 170 kg N/ha result (Calc. A) and N demand per crop |
| **Schlagbezogene Aufzeichnungen + N-Saldo** per field and crop (>0.3 ha), within 14 days of each event | NAPV § 9 Abs. 6 (Anlage-5 farms); ÖPUL 16 | Calc. B/C; electronic |
| **Planned fertilisation** (_Düngeplanung_) by 28 Feb | SRL 2.16 | caps per field, planned N, carry-over |
| Feldmiete log | NAPV § 9 Abs. 7 | date built, field, date cleared |
| Manure transfer contracts register | NAPV § 6, § 9 Abs. 3 | file attachments |
| Retention 7 years from end of calendar year; export on request | NAPV § 8 Abs. 3, § 9 Abs. 6 | archive per Erntejahr, never delete |

farmdok has two exports: `Schlagbezogene Bilanzierung GWA` (field-level balance, XLS) and `Gesamtbetriebliche Düngeplanung (Ist-Werte)` (whole-farm report, PDF: LN, N ab Lager with transfers and the 170 kg check, field-applied N with 175/210, annually effective N, caps per crop, farm-wide comparison, phosphorus balance, storage).

### 10.3 Versioned data, not code constants

Values change by amendment (NAPV changed 2024; SRL changes by application year; RL-SGD editions). Store as **effective-dated data keyed by Erntejahr/Antragsjahr**, each row carrying `source` (e.g. "NAPV Anlage 3 Abschn. I Tab. 2, BGBl. II 277/2024") and `valid_from/valid_to`:

| Data set | Source | Dimensions |
|---|---|---|
| N caps Tab. 1/Tab. 2 incl. yield bands | NAPV Anlage 3 Abschn. I | crop × Ertragslage × area type |
| Vorfrucht N | NAPV Anlage 3 Abschn. III | predecessor class |
| Entzugsfaktoren, Tab. 2 matrix | NAPV Anlage 3 Abschn. V | crop (× Ertragslage) / RP × Kornfeuchte |
| Anlage 4 N per place; Anlage 1 m³ | NAPV | animal category × manure system |
| Loss %, Jahreswirksamkeit, NH4 shares | NAPV § 1 Z 14, Anlage 2; RL-SGD Tab. 63 | manure type |
| Anlage 5 KG list; Annex G KG list | NAPV; SRL Annexes | KG-Nr. |
| Thresholds and dates (15/5/2 ha, 90 %, 0.3 ha, 31 Jan, 28 Feb, 14 days, Sperrfristen, 60 kg, 100 kg) | NAPV; SRL | rule table with validity |
| ÖPUL carry-over parameters (threshold 10 → 20, cap 100 from 2025; f 0.8/0.6; region map) | SRL 2.16; AMA-GWA 4.3 | application year |
| P rule (100 kg P2O5) | GSP-AV Anlage 2 | year |

A field's Ertragslage, area type and region must be stored **with the Erntejahr** so that old reports reproduce.

### 10.4 farmdok "Schlagbezogene Bilanzierung" → legal concept

Observed in the three exports (2024–2026): one sheet, header (name, address, Betriebsnummer, Erntejahr), then one row per field × crop. Arithmetic checked on every data row: `Sum Zufuhr = Saldo Vf + Vorfrucht + Einsatz`, `Saldo = Zufuhr − Entzug`, `Saldo je Schlag = Saldo × Hektar`, `Entzug = Ertrag × N-Entzug`.

| farmdok column (unit) | Legal concept | Source |
|---|---|---|
| FS, Schlagbezeichnung | Feldstück / Schlag | NAPV § 1 Abs. 2 Z 5, 13; § 9 Abs. 6 Z 1 |
| Hektar, Kultur | area, crop | § 9 Abs. 6 Z 1 |
| N geplant (kg N/ha) | planned N / demand after Vorfrucht ("Bedarf") | § 8 Abs. 1 Z 5; SRL planning by 28 Feb. Empty (0) in all rows of these exports |
| Ertrag (Ist) (t/ha, m³/ha), Feuchte (%), RP (% TM) | harvest amount and the inputs for Tab. 2 | § 9 Abs. 6 Z 5; Anlage 3 Abschn. V Tab. 2 |
| N-Entzug (kg/t, kg/m³) | Entzugsfaktor | Anlage 3 Abschn. V Tab. 1/2 |
| Saldo Vf. (kg N/ha) | carry-over after f (80 %/60 %) | SRL 2.16; AMA-GWA 4.3. Always 0 in these exports ⇒ **not verified** that it is added to Sum Zufuhr |
| + Vorfrucht | Vorfruchtwirkung (Ø) | Anlage 3 Abschn. III, Abschn. V Tab. 3 |
| + Einsatz (jahreswirksam, incl. irrigation) | Summe N aus aktiver Düngung | § 8 Abs. 1 Z 3–4; footnote ** of the export |
| Sum Zufuhr, − Entzug, Saldo (kg N/ha) | Tab. 3 "pro ha" | Anlage 3 Abschn. V Tab. 3 |
| Sum Zufuhr, − Entzug, Saldo (kg N/Schlag) | Tab. 3 "am Schlag" | same |
| Footnote text | cites NAPV Anlage 3 Abschn. 5 (Entzug), Abschn. 1 (Bedarf for crops without factor), ÖPUL GWA carry-over 80 %/60 % | – |

Observations to respect when matching line by line:
- For crops without Entzugsfaktor (observed: Ölkürbis, Sommerlinsen) farmdok shows an "N-Entzug" per t that back-computes a total equal to the cap of the achieved Ertragslage (Table 2 for fields in Anlage-5 areas). It matches the NAPV rule (Abschn. V para. 2).
- Soja (**resolved by use case, 14 Dec 2026**): (a) **NAPV-Saldo** (§ 9 Abs. 6 farms; Anlage 5; NAPV Anlage 3 Abschn. V) = Zufuhr − Entzug with Entzug = yield × **55 kg N/t** (farmdok does this for every report); (b) **ÖPUL-16-Saldo** uses, "abweichend zu der Berechnung der NAPV", the **crop N demand** (0, or 50/60 per NAPV Anlage 3 Tab. 1/2) for Körnerleguminosen; non-N-consuming crops like soy are allowed, but the N must be passed on to the following crop (AMA-GWA Apr 2026, 4.3 pp. 4–5; **non-binding Merkblatt** – SRL 2.16 p. 74 is the binding text, verified for the carry-over rule only). **Deviation from farmdok** = farmdok shows 55 for both. Cropstar must label which Saldo a number belongs to; for a Bio farm without measure 16, only (a) applies if the NAPV Saldo duty applies at all.
- Wheat Entzug outside the table's grid (e.g. 12.5 % moisture, or crude protein below 11 %) is consistent in every exported row with **the nearest table cell, clamped to the table's range, halves rounded up** (12.5 % → 13 % column; 10.5 % RP → 11 % row; 16.6 % moisture → 16 % column). The NAPV states no rule for values between or outside the table's steps; Cropstar uses the same rule and names it in every explanation.
- farmdok `Pflanzenbaujournal`: columns Datum, Feldstück-Nr., Kultur, Tätigkeit, Produkt, Menge — fertiliser events come from here; N conversion to jahreswirksam is done by the farmdok product master data. Cropstar needs a product master with N content/type to replace it.

## 11. Unverified or discrepant (flagged)

1. **Contents of NAPV amendments** 198/2024 and 277/2024 are now summarised in § 0 (read in RIS); entry-into-force clauses not found; RIS per-date version history not checked (only "no later amendment as of 14.12.2026"). Checked 15 Dec 2026: in Anlage 3, 198/2024 only replaced the last sentence of Abschn. II ("angebaute" → "zu erntende") and of Abschn. III (predecessor effect after vegetables); 277/2024 changed no annex. The arable tables (Anlage 3 Abschn. I, III, V; Anlage 5) are therefore unchanged since 1 Jan 2023.
2. **SRL version for Erntejahr 2026:** AMA copy 20261001 now read; version table in § 12.5. Differences 2026 vs 2027 only identified where marked "2".
3. **Ertragslage choice for the Körnermais Entzug factor** (13/12.5/12/11.5/11): assumed to follow the **achieved** yield band; the NAPV text does not state it explicitly.
4. **WRG 175/210 as farm average** (RL-SGD 5.6) is an interpretation; WRG text is per ha. RL-SGD 5.6 "Grenzwert 2: 175 bzw. 210 kg Nff/ha LN im Betriebsdurchschnitt" is **not** a NAPV rule (the NAPV § 7 has only the 170 kg limit and the caps). RL-SGD wording "N-zehrend: 2/3 der Kulturen > 80 kg N Bedarf" was not verified against another source.
5. **NH4 share Legehühnergülle:** NAPV Anlage 2 = 60 %, RL-SGD Tab. 66 = 70 %. NAPV is binding.
6. **Anlage-5 "Betriebssitz" vs "Lage":** AMA-KOND reads § 9 as seat-based; the legal text says "gelegene Betriebe". Check with the authority if a farm straddles KGs.
7. **Nmin duty outside vegetables:** none found in NAPV or SRL 2.16 text; only soil samples (N, P, K, pH, humus) once by 31 Dec 2026.
8. ~~Retention~~ **Resolved:** GSP-AV § 16 (RIS 20012055, 14.12.2026): documents of annual INVEKOS measures 4 years from end of the calendar year of payment; multi-year measures 4 years from end of the commitment period; "soweit nicht nach anderen Vorschriften längere Aufbewahrungspflichten bestehen" → NAPV's 7 years prevail where they apply.
9. **ÖPUL measures 17 and 24** read in the SRL text (see § 12); Graz–Bad Radkersburg programme text still not read.
10. ~~**"Düngeempfehlungen für alle INVEKOS-Kulturen" list at AMA**~~ **Resolved 15 Dec 2026:** the list is the AMA document _"Düngewerte für die Nährstoffe Stickstoff, Phosphor und Kalium"_, published on the AMA page _Konditionalität → Formulare / Merkblätter_ (not on the ÖPUL pages). It lists **Sommerlinsen and Winterlinsen** with **60 kg N/ha (standard) | 50 kg N/ha (Nitratrisikogebiet)** in every yield band. Its legal status is "Aufstellung zur Information – ohne Gewähr" (non-binding). Details, versions and URLs: § 17.2. **Still open:** where farmdok's 40 kg N/ha for Sommerlinsen comes from (not found in any source read, § 17.2.4).
11. **Whole-farm farmdok reports** `Gesamtbetriebliche_Düngeplanung_(Ist-Werte)` for **2025 and 2026** (dated 6 Nov 2026) exist locally but are **not yet reconciled** with this note (170 kg check, N-Anfall, farm-level figures) — they need a separate technical comparison; this note makes no statement about their values. Earlier statement "not available" is obsolete. Still **unconfirmed:** farmdok column semantics for `Saldo Vf.` in `Sum Zufuhr` (inferred from the AMA-GWA example, not tested; all values 0). Local data only; not sent to external services.
12. **duengerrechner.at** (candidate "NAPV-Rechner") returned an "unsupported browser" page and could not be assessed; no "NAPV-Rechner" by BML/AMA was found.
13. **Other Länder's Schongebiet ordinances** and the grassland N caps (Anlage 3 Abschn. VI), vegetable calculations (Abschn. II + Tab. 3) and the Emissionsgesetz Luft are only mentioned, not analysed.
14. LK NÖ article (11 Nov 2026) says "ab 1. November verboten" for readily soluble N after harvest; NAPV § 2 Abs. 1 Z 1 says 15 Oct, with 31 Oct for rape/barley/catch crops sown by 15 Oct. NAPV wins; the article is secondary.

## 12. ÖPUL 2023 measure catalogue — checked inventory (Bio arable focus)

**Method.** All 26 measures of the SRL ÖPUL 2023 (AMA copy 20261001, § 2.x) were screened for: fertiliser/nutrient-input bans or limits, record/balance duties, fertiliser-admissibility rules. Annexes: E, G, L read (rest see § 15). AMA-MB read only for 1B, 2, 6, 7, 9, 16. Decision: **IN** = fertilisation-relevant and applicable to Bio arable farms (possibly conditional); **IN-cond** = in scope but only with option/area/combination; **OUT-no-fert** = relevant to Bio arable, no fertiliser link found → § 14; **OUT-not-arable** = grassland/Alm/animal/perennial crops; **OPEN** = not analysed in sufficient depth. "Applicable to Bio" is never assumed; the farm's actual applications (Mehrfachantrag) decide.

**12.1 Duration (SRL):** annual: 1C, 5, 6, 7, 9, 10, 13, 15, 20–24; multi-year (min. 4 years, to 31 Dec 2028): 1A, 1B, 2, 3, 4, 8, 11, 12, 14, 16, 17, 18, 19.

**12.2 Catalogue**

| # | Measure | Decision | Fertiliser-relevant content (SRL page) |
|---|---|---|---|
| 1A | UBB (Umweltgerechte und biodiversitätsfördernde Bewirtschaftung) | **IN-cond** (excluded at farm level with 1B except Bio-Teilbetrieb) | biodiversity areas: no fertilisation from 1 Jan of the first declaration year until tillage/re-declaration; grassland variants with no-fertiliser periods; pp. 28–35 |
| 1B | Biologische Wirtschaftsweise | **IN** | farm must comply with Reg. (EU) 2018/848 on purchase, storage, use of inputs; registered with Lebensmittelbehörde, Kontrollstelle contract from 1 Jan of first year; **no additional ÖPUL fertiliser limits beyond 2018/848** found; biodiversity areas: no fertiliser from 1 Jan of the first declaration year until tillage (AMA-MB 1B 6.1.4.3, p. 15); Mehrnutzenhecke: no fertiliser/PSM; Zuschlag Wildkräuter-/Brutflächen (cereal in double row spacing, no fertiliser/PSM/driving 15 Mar–30 Jun); Zuschlag Kreislaufwirtschaft Acker (from AJ 2025: > 15 % legume/ley area, < 1.40 RGVE/ha Futterfläche; applied automatically); Teilbetrieb: separate fertiliser storage; pp. 36–45. Premium arable 221.4 €/ha, 235.0 from 2025 |
| 1C | Nicht-produktive Ackerflächen/Agroforst | **IN-cond** (not combinable with 1A/1B except Teilbetriebe) | no PSM and no fertilisation from 1 Jan of the first declaration year until tillage (from AJ 2025); p. 46 |
| 2 | Einschränkung ertragssteigernder Betriebsmittel | **IN-cond** (requires 1A; excluded with 1B except Teilbetrieb; 2 × 16 = reduced premium, Annex L "a") | § 4.3 |
| 3 | Heuwirtschaft | OUT-no-fert (listed § 14) | requires 1A or 1B, ≥ 2 ha Mähwiese/Mähweide and livestock farm; silage ban on the whole farm; supports mown grassland **and Ackerfutter**; **no fertiliser duty found** in the measure text; p. 50 |
| 4 | Bewirtschaftung von Bergmähdern | OUT-not-arable | Bergmähder > 1,200 m; "Verzicht auf die Ausbringung von Düngemitteln mit Ausnahme von Festmist", no sewage sludge; PSM only substances allowed under 2018/848; p. 51 |
| 5 | Erhaltung gefährdeter Nutztierrassen | OUT-not-arable | per-animal breeding measure; no fertiliser text found; p. 52 |
| 6 | Begrünung – Zwischenfruchtanbau | **IN** (6 × 7 exclusive) | no mineral N from establishment to end of variant's greening period; combined fertilising at sowing excluded; § 4.3; sowing/tillage dates by variant (V1: sow ≤ 10 Aug, ≥ 70 days, not before 15 Sep from AJ 2025; up to 2024: ≤ 31 Jul, tillage ≥ 10 Oct); min. 1.5 ha arable; pp. 54–56 |
| 7 | Begrünung – System Immergrün | **IN** | ≥ 85 % of arable land green (gap limits ≤ 30/30/50 days); field records harvest/establishment/tillage for the whole arable area 1 Jan–31 Dec; mineral N banned from establishment to end of the NAPV ban period in the following year; pp. 57–58 |
| 8 | Erosionsschutz Acker | **IN-cond** (requires 6 or 7; combinable with 1B) | Begrünte Abflusswege: no PSM/fertiliser from 1 Jan of the first declaration year until tillage; Untersaaten: no tillage/herbicide after establishment; Annex F (Eintragspfade) not read in detail; pp. 59–60 |
| 9 | Bodennahe Ausbringung flüssiger Wirtschaftsdünger / Gülleseparation | **IN-cond** (only with liquid manure/biogas slurry; combinable with 1B) | field-level record of amount, type (incl. Biogasgülle), date, technique; third-party equipment: invoices; paid per m³ (1.1/1.5/1.7 €/m³) up to 50 m³ per ha düngungswürdige area; quantity applied for in Mehrfachantrag (AMA-MB 9, Okt 2026); "stark N-reduzierte Fütterung" not combinable with the same in 16; pp. 61–63 |
| 10 | Erosionsschutz Wein, Obst und Hopfen | OUT-not-arable | perennial crops; no fertiliser text found; p. 64 |
| 11 | Herbizidverzicht Wein, Obst und Hopfen | OUT-not-arable | no fertiliser text found; p. 66 |
| 12 | Insektizidverzicht Wein, Obst und Hopfen | OUT-not-arable | no fertiliser text found; p. 67 |
| 13 | Einsatz von Nützlingen im geschützten Anbau | OUT-not-arable (protected cultivation) | no fertiliser text found; p. 68 |
| 14 | Almbewirtschaftung | OUT-not-arable | Alm; "Verzicht auf die Ausbringung von Düngemitteln, zulässig sind Düngemittel gemäß VO (EU) 2018/848"; no Alm-fremde Gülle; Annex E "Düngemanagement" options (NAD1–3, 2.2/4.3/10.8 €/ha from 1 Jan 2024); pp. 69–71 (earlier title "Alpung und Behirtung" was wrong) |
| 15 | Tierwohl – Behirtung | OUT-not-arable | herding on Almweiden, requires measure 14; p. 72 |
| 16 | Vorbeugender Grundwasserschutz Acker | **IN-cond** (Annex-G area; needs 6 or 7; × 1B = 50 % base premium) | § 4.2 |
| 17 | Humuserhalt und Bodenschutz auf umbruchsfähigem Grünland | OUT-not-arable | grassland; soil samples, "Düngeplanung" course content; pp. 78–79 |
| 18 | Naturschutz | **IN-cond (project-specific)** → § 12.6 | only with Projektbestätigung; arable fertiliser conditions per field from Annex I (codes SA01, AA03, AA06, AC01, AC03, BA03/04, BB01/03/07; N-Flächen ND01–ND18); pp. 80–81, Annex I pp. 62–90 |
| 19 | Ergebnisorientierte Bewirtschaftung | **IN-cond (project-specific)** → § 12.6 | Projektbestätigung with indicators (Annex K); **no fertiliser rule** found in Annex K arable indicators (p. 92 read for Acker; no "Düng" keyword hit on pp. 92–103); no combination with other measures except 23 and landscape-element payments of 1A/1B; pp. 82–83 |
| 20 | Tierwohl – Weide | OUT-not-arable | grazing animals; no fertiliser text found; p. 84 |
| 21 | Tierwohl – Stallhaltung Rinder | OUT-not-arable | housing + Festmistkompostierung (manure treatment, no application rule found); p. 86 |
| 22 | Tierwohl – Schweinehaltung | OUT-not-arable | housing/free range/feed; Festmistkompostierung from AJ 2025; p. 88 |
| 23 | Natura 2000 und andere Schutzgebiete – Landwirtschaft | OUT-not-arable (grassland only) | **Mähwiesen/Mähweiden** in Natura 2000 areas: GI05–GI07 "keine Düngung" (351.0/264.6/183.6 €/ha); needs Projektbestätigung of the Land; p. 91 |
| 24 | Wasserrahmenrichtlinie – Landwirtschaft | **regional** → § 14 | Graz–Bad Radkersburg only; N caps by Düngeklasse; p. 93 |

Titles and page numbers verified against the SRL heading list (AMA copy 20261001, version 2026-0.267.890). "no fertiliser text found" = keyword scan (Dünge/Mist/Gülle/Stickstoff/Nährstoff) over the measure pages, not a legal conclusion.

**12.6 Measures 18/19/23 — fertiliser relevance for Bio arable (checked 14 Dec 2026)**
- **Nature of the rules:** not general; the **Projektbestätigung** of the Land (18, 23) or of the BMLUK-appointed body (19) fixes the area-specific conditions (SRL 2.18 p. 80; 2.19 p. 82; Annex I intro: "$" = dates set by the nature authority in the Projektbestätigung; Annex J p. 91 = combinability of codes). Annex I and K can be read in general; the individual confirmation cannot → **per-field data must come from the farmer's Projektbestätigung**.
- **Measure 18, always (all included areas), SRL p. 80:** no additional fertilisation on pastures (except Mähweiden), no sewage sludge/sludge compost; records: **Weidetagebuch** if grazing is obligatory (animal category/group, Feldstück, grazing periods, reasons for interruption).
- **Measure 18, Annex I Acker (pp. 72–76), fertiliser-relevant codes:** SA01 (Ackerstilllegung: Düngung, PSM and use of growth forbidden, 540 €/ha), AA03 (no driving/tillage/fertilisation/PSM between $1 and $2), AA06 (no fertiliser and PSM on whole Schlag, 356.4 €/ha), AC01 (no fertilisation, not combinable with AA06), AC03 (only Festmist), BB01 (no fertilisation), BB03 (only Festmist), BB07 (Wirtschaftsdünger only from 1 Sep), BA03/BA04 (pasture use, no additional fertilisation, Weidetagebuch). Annex I **N-Flächen** (non-premium areas) include ND01 (only lime), **ND02 (fertilisers per Reg. (EU) 2018/848 allowed)**, ND04 (no fertilisation), ND05 (only Wirtschaftsdünger), ND12–ND18 (timing, every second year, Festmist/compost only, Urgesteinsmehl only). Grassland codes in Annex I pp. 62–71 not itemised.
- **Bio arable relevance:** can apply to Bio farms (e.g. Ackerstilllegung SA01, AA06); a Bio farm that is allowed to fertilise under 2018/848 is **additionally** restricted by the field's code; the Annex codes do not replace Bio law. ND02 refers to 2018/848 explicitly, but the same field can carry stricter codes.
- **Measure 19:** indicators (Annex K, Acker: Ackerbrachen EBAB01–05, bewirtschaftete Ackerflächen EBAA…) are species/habitat indicators; no fertiliser rule seen in the arable part (p. 92); fields are "nicht prämienkombinierbar" with other measures except 23 and landscape-element payments of 1A/1B (p. 83) → participation changes what else can be claimed on the same Einzelfläche. Annex K pp. 93–103 (habitats, premium calculation): only keyword-scanned ("Düng", no hits), not read line by line.
- **Measure 23:** only mown grassland/Mähweiden; **not arable**; GI05–GI07 = fertiliser ban at 1/2/3 cuts.
- **Records implied (for Cropstar):** per field and year: measure/code list from the Projektbestätigung, fertiliser ban/permission flags with dates ($1/$2), Weidetagebuch where required. **Limit:** concrete values depend on each individual confirmation; Cropstar can store and display them but not derive them.

**12.3 Combination rules (SRL p. 18; Annex L, Einzelflächen level; x = combinable, a = with Prämienabschlag):** farm-level: 1B excludes 1A/2/11/12 (except Bio-Teilbetriebe); 6 and 7 exclusive; 1C not with 1A/1B except Teilbetriebe; "stark N-reduzierte Fütterung" in 9 and 16 not combinable. Field-level: 1B combines with 6, 7, 8, 9, 24; 16 with 1B = "a". Footnotes: Wien option "Humusaufbau und Erosionsschutz" (16) → no premium from 8 on those fields; "Begrünte Abflusswege" (8) and "Auswaschungsgefährdete Ackerflächen" (16) with 1A/1B only for the landscape-element payment. **Marker 2 (from 2027):** new UBB supplement "biologische Wirtschaftsweise" (80 €/ha) for non-1B farms; whether such a farm may also take measure 2 is **open**.

**12.4 Sanction/records.** Content violations (e.g. fertiliser bans) are sanctioned under GSP-AV § 48; documents retained per GSP-AV § 16 (§ 11 item 8).

**12.5 Version table (application year = ÖPUL Antragsjahr, not harvest/calendar year):**

| Application year | SRL version | Notes |
|---|---|---|
| 2023 | Stammfassung GZ 2022-0.592.691 | not analysed |
| 2024 | + marker 1a (from 1 Jan 2024) | Annex G map "up to AJ 2024" |
| 2025, 2026 | + marker 1b (from 1 Jan 2025) | enlarged Annex G; measure 16 carry-over threshold 20 kg, 100 kg cap; 8.10 Kreislaufwirtschaft; Cultan; catch crop V1 dates |
| 2027 | + marker 2 (2nd change GZ 2026-0.267.890, from 1 Jan 2027; PSM item from AJ 2026) | only marked content verified; AMA-MB (Okt 2026) may already contain 2027 content → **open** |

## 13. Organic (Bio) rules for fertilisation

### 13.1 Reg. (EU) 2018/848, Annex II Part I (consolidated 25 Mar 2025; German text)

| Nr. | Content (quoted/paraphrased) |
|---|---|
| 1.9.1 | tillage/cultivation must maintain or increase soil organic matter, prevent compaction and erosion |
| 1.9.2 | fertility via multi-year rotation incl. obligatory legumes (main crop or undersown) and green manures (exception grassland/perennial fodder), and organic-origin manure/preferably compost |
| 1.9.3 | if needs cannot be met by 1.9.1/1.9.2: **only** fertilisers/soil improvers authorised under Art. 24, "nur in dem erforderlichen Maße". **Records (▼M10):** date(s) of use of each product, product name, quantity, crops and parcels |
| 1.9.4 | "Gesamtmenge des … ausgebrachten **Wirtschaftsdüngers tierischer Herkunft** im Sinne der Richtlinie 91/676/EWG darf **170 kg Stickstoff je Jahr und Hektar landwirtschaftlicher Nutzfläche** nicht überschreiten"; applies to Stallmist, getrockneter Stallmist/Geflügelmist, Kompost aus tierischen Exkrementen, flüssige tierische Exkremente; counts organic **and in-conversion** production units |
| 1.9.5 | surplus manure from organic units may go to other farms only via written cooperation agreements with organic-compliant farms; the 1.9.4 limit is calculated across all organic units in the agreement |
| 1.9.6/1.9.7/1.9.9 | microbial and compost-activation preparations; biodynamic preparations allowed |
| 1.9.8 | "Mineralische Stickstoffdünger dürfen nicht verwendet werden." |
| 1.6.6 (livestock) | separate: stocking ≤ 170 kg organic N/ha/yr agricultural area (not the application limit) |

Not quoted: Art. 12, Art. 24 themselves (§ 15).

### 13.2 Implementing Reg. (EU) 2021/1165 Annex II (consolidated 1 Jan 2026) — conditions, **not** a positive list for Cropstar

Intro: products only if compliant with Union/national fertiliser law (Reg. 2003/2003, (EU) 2019/1009) and animal by-product law (Reg. 1069/2009, 142/2011); the right column gives the organic conditions. Examples (non-exhaustive; read the Annex for each product):
- Stallmist, dried manure, composted animal excrement, liquid excrement: "Erzeugnis darf nicht aus industrieller Tierhaltung stammen"; liquid only after controlled fermentation and/or suitable dilution.
- Compost/fermented biowaste: only separately collected biowaste from closed, controlled collection system; heavy-metal limits in mg/kg dry matter (Cd 0.7, Cu 70, Ni 25, Pb 45, Zn 200, Hg 0.4, Cr total 70, Cr VI not detectable).
- Biogas digestate with animal by-products: only with feedstock listed in the Annex.
- Animal by-products (Cat. 3, Cat. 2 gut content), blood/horn/bone/fish meal, hydrolysed protein: not from industrial livestock, Reg. 142/2011 processes, **not on edible parts**, Cr VI not detectable.
- Peat only horticulture; algae/wood/Ölkuchen/Schlempe with processing conditions (no ammonia Schlempe); rock phosphate, Kali-salts, Kieserit, gypsum, trace elements etc. with minimum contents and "natural origin" conditions.

**Consequence:** the admissibility of a product depends on **origin** (industrial livestock?), **processing**, Annex conditions and the **organic/conversion status** of the product. Cropstar must not mark a product "allowed" from its N content; the lookup tool referred to by AMA is <https://www.betriebsmittelbewertung.at> (EASY-CERT; AMA-MB 1B) – a service, not law; its status as binding was not verified.

### 13.3 The 170 kg N figures — **do not equate**

| Figure | Source | Basis |
|---|---|---|
| 170 kg N/ha/yr from **animal-origin manure** applied on organic + conversion units | 2018/848 Annex II 1.9.4 | Wirtschaftsdünger tierischer Herkunft per RL 91/676/EWG; no "ab Lager" wording in the text read |
| 170 kg organic N/ha stocking limit | 2018/848 Annex II 1.6.6 | livestock density, not application |
| 170 kg N/ha LN from livestock "after Stall-/Lagerverluste" | SRL 2.2 (measure 2) | ÖPUL duty, only with measure 2 |
| 170 kg N/ha NAPV | NAPV § 7 / § 2 | **Gesamt-N from Wirtschaftsdünger** per NAPV rules (§ 2 above) |
| 170 kg Gesamt-N "ab Lager" incl. own manure (organic-origin farm-external inputs) | **Bio Austria** 2.1.2.5.2 | voluntary association standard (§ 13.4) |

Whether the NAPV figure and 1.9.4 are computed identically (Gesamt-N, loss deduction) is **not verified**; Cropstar should keep separate named limits.

### 13.4 Austrian execution and association standards

- **EU-QuaDG** (RIS 20009335, 14.12.2026): implements 2018/848; § 3 control system via Landeshauptmann; § 8 duty to keep records and tolerate controls; § 9 Abs. 3 – the minister **may** issue national rules per Art. 20/21(2)(b) by Verordnung; § 9 Abs. 4 – may declare uniform control-body rules binding; § 18 Verwaltungsstrafen. **A concrete Austrian Bio Verordnung on fertilisation was not found** (RIS title search, not exhaustive) → treat as **open**; do not assume national rules beyond EU law.
- **BIO AUSTRIA Produktionsrichtlinien** (Nov 2025; voluntary, member-only, stricter, **not automatically federal law**): 2.1.2.5 farm-external organic or mineral fertilisers only supplementarily; BIO AUSTRIA approval for conventional-origin organic N fertilisers and Agrogasgülle; 2.1.2.5.2: Gesamt-N **ab Lager** ≤ 170 kg/ha LN and year **including own manure** (exceedable for special crops – Feldgemüse, Kartoffel, Kürbis, Wein etc. – but never > 170 kg N ab Lager from animal fertiliser; NAPV also applies); 2.1.2.5.3 conventional-origin: ≤ 170 kg, approvable amount per crop in kg Njw (arable incl. Druschgewürze max 25 kg Njw/ha, with ≥ 20 % legumes or 15 % legumes + 15 % catch crops); 2.1.2.6 records: product name, date, quantity, crop and parcel. Other associations: not checked.

## 14. Listed only — out of scope

**Scope split (corrected 14 Dec 2026):** The **federal** NAPV including **Anlage 5** (KG list, lower caps Tab. 2, § 9 records; §§ 1–4, 6) and the **federal** ÖPUL 16 with its **Annex G Gebietskulisse** (§ 4.2) stay **in scope**, also where applicability depends on a KG list. Out of scope are only **additional Land-, Bescheid- or programme-specific** duties.

**Regional / water-law rules (type, source; not analysed):** WRG 1959 (RIS 10010290) § 34 Wasserschutzgebiete (Bescheid), § 35 Schongebiete, § 33f Programm zur Verbesserung der Grundwasserqualität (Landeshauptmann Verordnung); SRL 2.16 OÖ add-ons (region-specific part of a federal measure; summarised in § 4.2 only because the app must flag it); SRL 2.24 WRRL Graz–Bad Radkersburg (Grundwasserschutzprogramm 2018); Land-specific nature-conservation Projektbestätigungen (§ 12.6); concrete Land ordinances/Bescheide: not researched.

**ÖPUL measures relevant for Bio arable but without fertiliser link (listed, not analysed):** 3 Heuwirtschaft (also Ackerfutter; needs 1A/1B), 5, 8 parts (Untersaat), 19 Ergebnisorientierte Bewirtschaftung (indicators only), 1C parts; non-arable measures 4, 10–15, 17, 20–23 are itemised in § 12.2 with reasons.

## 15. Remaining research gaps

- Annexes F (Eintragspfade, ~27 pp.), H and parts of I (grassland codes), K (pp. 93–103) not read line by line; Annexes E, G intro, I Acker/N-Flächen, J intro, K Acker p. 92, L read. For 18/19/23 the **individual Projektbestätigung** (per field) is outside what a general reading can resolve; the general Annex codes are listed in § 12.6.
- Annexes were read in the BMLUK **"ab 2027" consolidated** file (title of file); Annex content for application years 2025/2026 only identified where marked 1a/1b (e.g. Annex G map, Annex I BI01/BI02 "from AJ 2025"); a separate 2025/2026 Annex version was **not** compared. Same for the SRL main text (AMA copy 20261001 = version with 2nd change).
- Annex I codes were read for arable chapters (S, A, B, T, N-Flächen fertiliser lines) via text extraction; table cells were truncated in places (e.g. ND-codes with line breaks), so itemised codes are **examples of fertiliser-relevant codes, not a verified complete code list**.
- Annex L cell reading for 18/19/23 against 1B/2/6/7/8/9/16 combinations not rechecked beyond SRL text statements (18/19: not combinable with other measures except 23 and landscape-element payments of 1A/1B).
- AMA-MB per year not compared; Okt 2026 versions may already include 2027 changes; MB for 1A, 1C, 3–5, 8, 10–15, 17–24 not (fully) read.
- Reg. 2018/848 consolidated versions 2022–2025 not diffed (►M10 source not identified); Art. 12 and 24 not quoted; Reg. 2021/1165 earlier consolidations not diffed – 2025/2026/2027 organic text equals the version read only as verified for 2018/848 (25 Mar 2025) and 2021/1165 (1 Jan 2026); other dates **open**.
- No national Austrian Bio fertilisation Verordnung found; binding national interpretation (Bio-Kontrollstellen guidelines, "Bio-Erzeuger-Richtlinie") not verified.
- Whether 1A + marker-2 "Bio supplement" farms may take measure 2: open. Cultan product admissibility for Bio: open.
- Bio Austria rules read for fertilisation sections only; other associations not checked.
- NAPV per-date RIS version history and entry-into-force of 198/2024, 277/2024 not verified.
- Regional programmes (Land ordinances, Schongebiete) not researched.
- ~~Statements marked "Rows grouped" in § 12.2~~ resolved: titles of 3–5, 10–15, 17, 20–24 verified against the SRL heading list (14 Dec 2026). Exclusion reasons rest on keyword scans plus reading the lead text; AMA Merkblätter for these measures not read.

## 16. Cropstar implications (no recommendations, no false "all clear")

1. Store settings **per farm and harvest year** (Erntejahr), with separate fields for calendar year, harvest year and ÖPUL application year; "copy from last year" creates an **independently editable copy**.
2. Rules and ÖPUL options are **spatially/temporally scoped**: option flags per farm/field/year (1B, 6/7, 16 in Annex-G KG, 2, 9, supplements), with combination rules (§ 12.3) as checks, not assumptions.
3. Keep **farm level** (NAPV 170, § 8) and **field level** (§ 9, Saldo) separate; **planned vs actual** values separate (planned by 28 Feb, balance by 31 Jan in measure 16).
4. Attach **evidence** (product, date, amount, crop, parcel, invoices for third-party equipment) and show **missing/unproven values explicitly**; never produce a "compliant" result when inputs are missing.
5. Product master with origin, processing, organic status and Annex-II condition per product; no automatic "Bio-zulässig".
6. Show the 170 limits separately (§ 13.3) with their sources.
7. Soy: NAPV-Saldo 55 kg N/t vs ÖPUL-16 crop demand; label which one (§ 10.4); document deviation from farmdok.
8. Association (Verband) rules as optional, separately labelled profile, not federal law.
9. Version rule sets (law version + validity dates, § 12.5) so old calculations stay reproducible; unverified year versions flagged.
10. No fertiliser recommendations; plan checks only.

## 17. Lentils and ÖPUL 16 rules up to application year 2024 (researched 15 Dec 2026)

Two data questions answered against primary sources. **All retrieval dates: 15 Dec 2026.** No farm-identifying data. Older document versions that are no longer on the live ministry/AMA pages were read from Internet-Archive snapshots (marked "Wayback"); they are copies of the official PDFs (each opened and parsed without errors), but the archive is a third-party mirror.

### 17.1 Sources added

| ID | Source | Version / date | URL |
|---|---|---|---|
| **AMA-DW-2025b** | AMA _Düngewerte für die Nährstoffe Stickstoff, Phosphor und Kalium_ ("Tabelle der Düngewerte für die Nährstoffe N, P und K gem. SGD …, SGD im Weinbau/Obstbau/Christbaumkulturen und NAPV 2023 (Stand Juli 2024)"), 3 pp.; table title: "Düngewerte für Stickstoff (maximale Mengen in kg N/ha in jahreswirksamer Form)"; signature line "Fachbeirat für Bodenfruchtbarkeit und Bodenschutz" (p. 3) | **Version 27.11.2025** | <https://www.ama.at/media/zigbqt4v/duengewerte-fuer-die-naehrstoffe-stickstoff-phosphor-und-kalium_20251127.pdf> (linked from <https://www.ama.at/fachliche-informationen/konditionalitaet/formulare-merkblaetter>) |
| **AMA-DW-2025a** | same list | Version 05.03.2025 | Wayback 5 Oct 2025: `http://web.archive.org/web/20251005134633id_/https://www.ama.at/media/cwbd342f/duengewerte-fuer-die-naehrstoffe-stickstoff-phosphor-und-kalium_20250305.pdf` |
| **AMA-DW-2023** | same list, earlier title "Tabelle Düngewerte für die Nährstoffe N, P und K, Werte gem. SGD 8 und NAPV (2023)" | **Version 1 – 16.03.2023**; footer "Aufstellung zur Information – ohne Gewähr" | Wayback 9 Jun 2023: `http://web.archive.org/web/20230609100001id_/https://www.ama.at/getattachment/5e8f6743-f85c-4c05-9c96-422ec97d9821/Duengewerttabelle_V1.pdf` |
| **AMA-DW-2019** | predecessor "OEPUL2015_Duengewerte", "Werte laut Sachgerechter Düngung 7 und Nitrat-Aktionsprogramm 2018" | Version 3.0 – 24.10.2019 | Wayback 21 Jan 2022: `http://web.archive.org/web/20220121015503id_/https://www.ama.at/getattachment/21983e13-d84a-42e4-a715-500ecc29fc3c/OEPUL2015_Duengewerte_Stand_2019-10-24.pdf` |
| **SRL-0** | _Sonderrichtlinie ÖPUL 2023_, **Stammfassung** GZ 2022-0.592.691 ("Wien, 2023"; PDF created 17 Jan 2023), 85 pp. | applies to application years (AJ) 2023 and 2024 for the content read here | no longer at the live BMLUK `/dam/` path (HTTP 404 on 15 Dec 2026); Wayback 19 Apr 2025 of the BMLUK page: `http://web.archive.org/web/20250419135002id_/https://www.bmluk.gv.at/dam/jcr:d2051318-e7ad-4f9f-b5d0-1a4c173be001/SRL_OEPUL_2023.pdf` (live BMLUK page that listed it: <https://www.bmluk.gv.at/themen/landwirtschaft/gemeinsame-agrarpolitik-foerderungen/nationaler-strategieplan/foerderinfo/sonderrichtlinien-2023-2027/agrarumweltprogramm-oepul-ab-2023-inklusive-oekoregelungen.html>) |
| **SRL-0-Anh** | Annexes to SRL-0, 100 pp. (PDF created 17 Jan 2023) | Anhang G = pp. 38–58 | Wayback: `…/dam/jcr:bf89c599-2181-4179-84aa-15c8429c08fd/SRL_OEPUL_2023_Anhaenge.pdf` (same snapshot prefix as above) |
| **SRL-1** | SRL "Stammfassung 2022-0.592.691, zuletzt geändert mit 2024-0.489.174", 94 pp., PDF created 3 Oct 2024; filename `01_SRL_OEPUL_2023_ab_2024.pdf`. Despite the filename it already contains the **1b** content (margin markers "1b", e.g. measure 16 p. 74) | consolidated 1st change | Wayback: `…/dam/jcr:abe3d24d-9425-42a2-bff1-fa0180830f5c/01_SRL_OEPUL_2023_ab_2024.pdf`; Annexes (103 pp.): `…/dam/jcr:822c0059-0a13-4c0b-a3f3-9663127759ad/01_SRL_OEPUL_2023_Anhaenge_ab_2024.pdf` |

AMA-GWA (Stand April 2026), SRL (AMA copy 20261001 / BMLUK "ab 2027"), NAPV and RL-SGD are in § 0.

### 17.2 Question A — N cap for lentils

#### 17.2.1 Result

**A published value exists, but not in the NAPV and not in the RL-SGD.** It is in the AMA list (AMA-DW). The AMA list has the rows **Sommerlinsen** and **Winterlinsen** (no row "Linsen" in the 2023/2025 versions; the 2019 version had one row "Linsen"). Values, identical for Sommer- and Winterlinsen and in all three versions read (AMA-DW-2023 p. 1; AMA-DW-2025a p. 1; AMA-DW-2025b p. 1):

| Ertragslage (columns of the list) | niedrig | mittel | hoch 1 | hoch 2 | hoch 3 |
|---|---|---|---|---|---|
| Yield band, t/ha | < 3.0 | 3.0–5.0 | 5.0–6.5 | 6.5–8.0 | > 8.0 |
| **kg N/ha** (standard; "maximale Mengen … in jahreswirksamer Form") | **60** | **60** | **60** | **60** | **60** |
| **kg N/ha Nitratrisikogebiet** | **50** | **50** | **50** | **50** | **50** |

- The cap is **flat** across the five yield bands, so the Ertragslage does not matter for lentils. The yield bands themselves (up to > 8 t/ha) are far above lentil yields in practice; this is a property of the list, not a reading error (same band layout is repeated for the other pulses, e.g. Kichererbse < 4.0 / 4.0–6.0 / 6.0–6.5 / 6.5–8.0 / > 8.0, all 60 | 50).
- **Column meaning (read from the layout, not from a legend):** the first N figure of each band is "kg N/ha", the second "kg N/ha Nitratrisiko-Gebiet" (header cells of AMA-DW-2023 p. 1 and AMA-DW-2025b p. 1). That "Nitratrisikogebiet" means the **Anlage-5 areas** is **inferred**, because the same list gives exactly the NAPV Tab. 1/2 figures for Sojabohne (60 | 50) and for legume catch crops (40 | 30, 80 | 70); the list itself does not define the term in the part read.
- **Standard-table vs Anlage-5 table:** lentils → **60 (Tab. 1 equivalent) | 50 (Tab. 2 equivalent)**. Arithmetic cross-check against the NAPV rule for non-listed crops (Anlage 3 Abschn. I Tab. 2 note, "für andere nicht aufgelistete Kulturen … um 15 % zu reduzieren"): 60 × 0.85 = 51, the list says 50 (rounded to the figure used for soy). This is my calculation, not a source statement.
- **Different from the NAPV soy entry in one respect:** NAPV Tab. 1/2 for "Soja, Erbse, Bohne" is "**0 (60 ¹)**" / "**0 (50 ¹)**", footnote 1 = "bei Verwendung von nicht beimpftem Saatgut, bei mangelhaftem Knöllchenbesatz oder bei erstmaligem Anbau" (RIS NAPV, Anlage 3 Abschn. I Tab. 1 and footnote, read 15 Dec 2026). The AMA list shows **only the upper figure 60 | 50** for soy and for lentils and **does not reproduce the footnote condition** (footnotes on AMA-DW-2025b p. 3 are numbered 1)–5) and concern P/K only). So the list gives the maximum, and it does **not say** whether the default for lentils is 0 as for soy. Treating "0 unless …" as the rule for lentils would be an **analogy**, not a source.

#### 17.2.2 Where lentils are **not** listed (checked)

| Source | Result |
|---|---|
| NAPV Anlage 3 (RIS, read 15 Dec 2026) | no "Linse" in Abschn. I Tab. 1/2, Abschn. III (Vorfruchtwirkung) or Abschn. V Tab. 1 (Entzug). Abschn. I note below Tab. 1: "Für nicht aufgelistete Kulturen sind die Werte für die Mengenbegrenzung aus der einschlägigen Fachliteratur abzuleiten"; Tab. 2 note: reduce by 10 % (wheat, maize, rape) or 15 % (other) |
| NAPV Anlage 3 Abschn. V | "Für in den Tabellen 1 und 2 dieses Abschnittes nicht angeführte Kulturen hat die Bilanzierung durch Gegenüberstellung der tatsächlich ausgebrachten Düngemenge mit den Düngeobergrenzen der erzielten Ertragslage gemäß Abschnitt I zu erfolgen" (Vorfrucht, Nmin, Beregnung berücksichtigen) → for lentils the Saldo compares applied N with the cap above (60 or 50), **no Entzug factor** (kg N/t) exists in the NAPV for lentils |
| RL-SGD 8. Aufl. (BMLUK PDF, 186 pp., PDF dated 18 Feb 2025; full-text search, no hit for "Linse") | lentils are in none of: Tab. 26 yield classes (p. 60: Körnererbse, Ackerbohne, Sojabohne only), N ranges (p. 69: "Körnererbse, Ackerbohne 0–60; Sojabohne 0–60"), Vorfrucht table (p. 140: Ackerbohne, Erbse, Sojabohne 10/30/40/50), Entzug (p. 159: Körnererbse 32, Ackerbohne 42, Sojabohne 55). **p. 57** confirms the mechanism: "Die Düngeempfehlungen für sämtliche Kulturen, die im integrierten Verwaltungs- und Kontrollsystem enthalten sind, sind in einer Liste zusammengefasst, die über die AMA Homepage … zu finden ist … abgestimmt mit dem Fachbeirat für Bodenfruchtbarkeit und Bodenschutz" — that list is AMA-DW |
| AMA-GWA (Apr 2026) 4.3, pp. 4–5 | names soy, Ackerbohne, Körnererbse, Futterleguminosen and "weitere Ackerfutterkulturen" for the "N demand instead of yield × kg N/t" rule; lentils are **not named** (see 17.4) |

#### 17.2.3 Status: binding vs Fachliteratur

- **NAPV figures** (soy 0/60, 0/50 etc.): binding (Verordnung).
- **Lentil figure:** not in any legal text. The NAPV delegates non-listed crops to "einschlägige Fachliteratur". The AMA list is (a) the RL-SGD-referenced list agreed with the Fachbeirat (RL-SGD p. 57), (b) labelled "gem. … NAPV 2023" and "Aufstellung zur Information – ohne Gewähr" (AMA-DW-2023 and AMA-DW-2019, page footers; the two 2025 versions have no such footer, only the "Fachbeirat für Bodenfruchtbarkeit und Bodenschutz" line on p. 3 — whether the disclaimer was dropped on purpose is unknown). **Reading: a non-binding, official-body reference table that is the natural "Fachliteratur" value; whether a Kontrolle must accept exactly this value is not stated anywhere I read.** Mark as _Fachliteratur / information, not law_.
- Stability: the lentil row is **unchanged since the 2019 list** (60; the 2019 table has a different column layout, with "0 0" columns after the N value, not interpreted here), 16 Mar 2023, 5 Mar 2025 and 27 Nov 2025. No list dated 2024 was found online (only the three AMA-DW versions and the 2019 one in the archive index); the Erntejahr-2024 value is therefore **60 | 50 by continuity, not by a 2024-dated document**.

#### 17.2.4 The farmdok value of 40 kg N/ha (Sommerlinsen, harvest year 2024, 0.67 t/ha)

- **Not found** in the NAPV, the RL-SGD 8, or any of the four AMA list versions (2019, 03/2023, 03/2025, 11/2025): all give **60** for lentils. 0.67 t/ha falls in the lowest band (< 3.0), where the list also says 60 | 50.
- Where "40" does occur in these sources (none is about lentils): NAPV Tab. 1 "Zwischenfrucht(futter)bau mit Leguminosen **40**"; RL-SGD p. 69 "Zwischenfrucht … mit Leguminosen (> 60 % Anteil) 0–40"; AMA list Amaranth / Elefantengras **40 | 35**; RL-SGD p. 69 Sonnenblume 40–60. A farmdok mapping of Sommerlinsen to one of these rows is conceivable but **unverified speculation**; the likely explanation is a farmdok-internal parameter or a different source. **Needs a question to farmdok (which source/version, which "Kulturgruppe")** — not answerable from public documents.
- Consequence for Cropstar: a 40 figure cannot be justified from the public AMA/NAPV/SGD material; the documented value is 60 | 50 (Fachliteratur status).
- **Hypothesis (Cropstar arithmetic, 15 Dec 2026, not confirmed by farmdok):** the fields concerned lie in Anlage-5 areas (cap 50) and carry a Vorfrucht credit of 10 kg N/ha in the same farmdok rows; 50 − 10 = 40. farmdok would then use the cap *after* the Vorfrucht credit as "Entzug" and add the credit again as supply (Saldo −30), counting the predecessor twice. Cropstar balances applied + Vorfrucht against the cap of the yield level (NAPV Anlage 3 Abschn. V, second paragraph): 0 + 10 − 50 = −40.
- **Confirmed by the reference check (15 Dec 2026, `verify-reference`, harvest years 2024–2026):** for crops without removal factor farmdok's field balance uses the cap of the yield level **minus the predecessor credit** as "Entzug" and adds the credit again as supply (Ölkürbis 2026: 55 − 20 = 35; Sommerlinsen 2024: 50 − 10 = 40). In every row with manure farmdok's field balance "Einsatz" is total N × availability **without the 9 % application loss** (e.g. 22.5 vs 22.5 × 0.91 = 20.5 kg N/ha), while its whole-farm report applies the loss (NAPV § 1 Abs. 2 Z 14 requires it). farmdok's whole-farm crop table omits Ackerfutter and crops with cap 0, and showed lentils with cap 0. farmdok never fills "Saldo Vf." (carry-over).

#### 17.2.5 Closest analogue (labelled **analogy, not a source**)

If one had to explain the AMA lentil figure: it equals the NAPV Tab. 1/2 upper figure for **"Soja, Erbse, Bohne" (60 | 50)** and the AMA rows for Sojabohne, Sommerkörnererbsen, Sommerackerbohnen, Kichererbse, Lupinen, Platterbse, Wicken (all 60 | 50, AMA-DW-2025b p. 1). Reason: lentils are grain legumes with biological N fixation, and the AMA list groups them with these crops; AMA-KOND (Stand Juni 2024, p. 22, AJ-2024 exemption for non-productive areas) also lists Sommerlinsen/Winterlinsen among the **Leguminosen** next to Sojabohnen, Kichererbsen, Platterbsen etc. The "0 unless non-inoculated seed/poor nodulation/first cultivation" logic of NAPV footnote 1 is **not** documented for lentils.

**Vorfruchtwirkung of lentils as a predecessor:** no value in NAPV Abschn. III or RL-SGD p. 140 (only Ackerbohne, Körnererbse 20 in the NAPV; Sojabohne 0). **Not found** for lentils; do not assume the Erbse/Ackerbohne value.

### 17.3 Question B — ÖPUL measure 16 for application years 2023 and 2024

#### 17.3.1 N-Saldo carry-over parameters before the 1b change

Sources: SRL-0 §2.16 pp. 65–66 (Maßnahmenteil "Seite 65 von 85"), SRL-1 §2.16 pp. 74–75 (version with 1b markers), AMA-GWA 4.3 pp. 4–5 and revision list pp. 15–16.

| Parameter | AJ 2023 and AJ 2024 | From AJ 2025 (1b) | Source |
|---|---|---|---|
| Carry-over threshold | Saldo **> 10 kg N/ha** (strictly greater; before reduction factor) | > 20 kg N/ha | SRL-0 p. 65: "Ein Stickstoffüberschuss von mehr als 10 kg/ha … ist für die Folgekultur zu berücksichtigen"; SRL-1 p. 74: "von mehr als 10 kg/ha bzw. ab dem Antragsjahr 2025 von mehr als 20 kg/ha"; AMA-GWA p. 4: "Bis einschließlich dem Antragsjahr 2024 muss ein Stickstoffüberschuss von mehr als 10 kg/ha (vor Abzug des Reduktionsfaktors) angerechnet werden" |
| Maximum carried (cap) | **none stated** | max. 100 kg N/ha (before factor) | SRL-0 p. 65 has no maximum; SRL-1 p. 74 "ab dem Antragsjahr 2025 jedoch max. 100 kg N/ha"; AMA-GWA p. 4 (also for crop failure: hail, drought) |
| Reduction factors | **0.80** in "nördliches und mittleres Burgenland, östliches Niederösterreich inkl. Tullnerfeld sowie Wien"; **0.60** "in den restlichen Gebieten gemäß Anhang G" | unchanged | SRL-0 p. 65; SRL-1 p. 74; AMA-GWA p. 4 |
| Autumn follow-up | Saldo **> 30 kg** (or > 0.3 ha Feldgemüse/Kürbis as predecessor, or break of Ackerfutter/Ackerbrache before 15 Nov) ⇒ next crop or measure-6/7 catch crop by **15 Nov**; crops harvested after 30 Sep exempt (not for the Ackerfutter break) | unchanged (the 30 kg / 15 Nov sentence is word-for-word identical in SRL-0 and SRL-1) | SRL-0 pp. 65–66; SRL-1 pp. 74–75; AMA-GWA p. 4 |
| Used catch crops | Entzug of a harvested catch crop (with its fertilisation, per RL-SGD removal figures) may reduce the carried Saldo; unused catch crops do not (Vorfruchtwirkung / N applied counts) | unchanged | SRL-0 p. 65; SRL-1 p. 74 |

AMA-GWA example for the boundary case (p. 5): Körnermais Eferdinger Becken, Saldo **20** → factor 0.6 → **12 kg/ha** carried **until AJ 2024**; from AJ 2025 nothing is carried (20 is not > 20). Which AJ a crop belongs to: AMA-GWA says the 2025 rules apply to "ab dem Antragsjahr 2025 bestehende oder angebaute Kulturen" (p. 4); a winter crop standing on 1 Jan 2025 would therefore already follow the new rules — **my reading, not stated explicitly**.

Formula for AJ ≤ 2024 (for the planner; replaces the § 4.2 2025 formula):

```
carry = 0                         if Saldo_prev ≤ 10
carry = Saldo_prev × f            if Saldo_prev  > 10      (no upper limit; f = 0.8 east/north, else 0.6)
```

Körnerleguminosen rule (N demand 0/50/60 instead of yield × kg N/t) is stated in AMA-GWA p. 4 without an AJ restriction; whether it was already in the April 2023 / October 2023 Merkblatt versions was **not verified** (the "Änderungen" list on pp. 15–16 lists chapter 4.3 only for the 2025 thresholds and the revised examples, not for this rule, so it is not recorded as new in that list).

#### 17.3.2 Gebietskulisse (Anhang G) for AJ 2023–2024

- **Original list:** SRL-0-Anh pp. 38–58 (p. 38 = a map; **pp. 39–58 = "Aufgliederung … nach Katastralgemeinden"**, columns "Bl | Politische Gemeinde | Katastralgemeinde | KG-Nr."). **1,533 distinct Katastralgemeinden**: Niederösterreich 618, Steiermark 349, Oberösterreich 288, Burgenland 157, Kärnten 94, Wien 27 (parsed from the PDF text by word position; every row has a numeric KG number, no duplicates).
- **Where published:** BMLUK page above (Annexes file of the Stammfassung, now only via Wayback snapshot of 19 Apr 2025). The AMA page <https://www.ama.at/fachliche-informationen/oepul/rechtliche-grundlagen> offers only the 2026 SRL/Anhänge today. AMA-GWA (3.3, p. 2) says the Gebietskulisse can be viewed in **eAMA INVEKOS-GIS**, legend "Gebietsabgrenzungen/Grundwasserschutz Acker" (not accessed: login-bound).
- **Machine-readable?** **No official CSV/XLSX/GIS download found.** Only (a) the PDF text table (extractable, two table columns per page) and (b) the map and the INVEKOS-GIS layer. A search of data.gv.at for the measure name (15 Dec 2026) returned no dataset (title-level skim only; "not found" is not "does not exist").
- **Two maps in SRL-1:** Annex G p. 38 "Abbildung 1 Gebietskulisse … **bis einschließlich Antragsjahr 2024**", p. 39 "Abbildung 1 … **ab dem Antragsjahr 2025** 1b" (SRL-1-Anhänge). The KG table in SRL-1 (pp. 40–59) is the **enlarged** list; it carries "1b" margin bars on pp. 51–54 (OÖ), and the bars are blocks, not per-row flags.
- **Superset test (computed, KG number as key):** SRL-1 list (1,565 distinct KG numbers after removing one row that is printed twice because of a layout wrap: Bergham 51106) **⊇** SRL-0 list (1,533): **0 KGs removed, 32 added, 1,533 identical**. All **32 additions are in Oberösterreich** (Bad Wimsbach-Neydharting 6, Gmunden "Schlagen" 1, Gschwandt 3, Kirchham 3, Laakirchen 8, Roitham 4, Vorchdorf 7; KG numbers 42103–42164 and 51103–51129). The current SRL ("ab 2027" file, 1,566 rows, same 1,565 distinct numbers) is **identical to SRL-1**. One spelling difference: KG 45609 "Goldwörth" (SRL-0) vs "Goldwört" (SRL-1/current, probably a typo).
- **Conclusion:** the AJ 2025+ list is a **strict superset** of the SRL-0 list (only additions, only OÖ). That the AJ **2024** area equals the SRL-0 list is **inferred** (SRL-1 labels the older map "bis einschließlich Antragsjahr 2024" and the additions carry the 1b marker, i.e. apply from AJ 2025; I did not diff the two map images and did not find a separate AJ-2024 table).
- **CSV saved:** `docs/research/oepul16-annex-g-2023-2024.csv`, header `kg_nr,name,land`, 1,533 rows sorted by KG number, UTF-8, LF. Source: SRL-0-Anh (Stammfassung, GZ 2022-0.592.691, annex PDF `SRL_OEPUL_2023_Anhaenge.pdf`, Annex G pp. 39–58), Wayback snapshot 19 Apr 2025 of the BMLUK page, retrieved 15 Dec 2026. `name` = Katastralgemeinde only (the Politische Gemeinde column is dropped); `land` = full Bundesland name; `kg_nr` without leading zeros (Vienna codes are four digits, e.g. 1103, as printed). It was produced by a parsing program from the PDF and checked for completeness (1,533 numeric, unique KG numbers; all names non-empty) — it was not proof-read row by row. For AJ ≥ 2025 add the 32 OÖ KGs from the current SRL Annex G; the CSV intentionally holds only the 2023–2024 list.

### 17.4 Remaining open points from this round

1. **farmdok's 40 kg N/ha for Sommerlinsen** — unexplained (17.2.4); ask farmdok.
2. **Binding force of the AMA list** for non-NAPV crops — no statement found (17.2.3).
3. **Footnote logic ("0 unless …") for lentils** — undocumented (17.2.1); the AMA figure is only the upper value 60 | 50.
4. **Lentils under the ÖPUL-16 "N demand instead of Entzug" rule:** AMA-GWA p. 4 names soy, Ackerbohne, Körnererbse, Futterleguminosen and Ackerfutter and speaks of "Körnerleguminosen" in general; lentils are not named. If lentils count as Körnerleguminosen, the demand figure would be 60 (50 in Anlage-5 areas) per 17.2.1 — **inference**, not verified with the AMA.
5. **No 2024-dated AMA-DW version** and no 2023/2024 AMA-GWA Merkblatt versions (April/October 2023, October 2024) were retrievable (live AMA page has only the latest; Wayback holds the AMA-DW versions above). AJ-2023/2024 statements rest on SRL-0/SRL-1 texts plus the AMA-GWA Stand April 2026, which explicitly keeps the "bis einschließlich Antragsjahr 2024" wording.
6. **Map comparison** of Annex G (to AJ 2024 vs. from AJ 2025) not done; the AJ-2024 = SRL-0 list equivalence is inferred (17.3.2).
7. § 12.5 still says AJ 2023 "not analysed": the measure 16 text of the Stammfassung is now read (17.3.1); other measures not re-read for 2023/2024.
