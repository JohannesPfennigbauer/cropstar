# Cropstar

Farm management for regenerative agriculture. This glossary fixes the words used in code,
UI and conversation. Area terms follow the Austrian AMA / INVEKOS standard; German is the
primary UI language, English names are used in code and the English UI.

## Organisation

**Farm** (de: _Betrieb_):
The agricultural holding that owns all farm data — fields, plots, tasks. Every piece of
farm data belongs to exactly one Farm, never to a User directly.
_Avoid_: Account, Tenant, Organisation, Hof

**Farm Identity** (de: _Betriebsidentität_):
The AMA farm number, the holder (_Bewirtschafter_) and the address of a Farm. Only Admins see
it; it heads the Farm's reports.

**User** (de: _Benutzer_):
A person who can sign in. A User has no farm data of their own; access comes only through
Memberships. Others see a User by name; the e-mail address is only for signing in.
_Avoid_: Account, Farmer (a Farmer is a role in the real world, not an identity)

**Membership** (de: _Mitgliedschaft_):
The link between one User and one Farm, carrying exactly one Role. A User can be a member
of several Farms, a Farm has several members.

**Role** (de: _Rolle_):
What a member may do on a Farm: **Admin** (de: _Admin_), **Worker** (de: _Mitarbeiter_)
or **Advisor** (de: _Berater_).

**Invitation** (de: _Einladung_):
A single-use, expiring link with which an Admin lets one person join a Farm in a given
Role. Whoever holds the link can accept it; it can be revoked until then.
_Avoid_: Invite code, Zugangscode

**Former Member** (de: _ehemaliges Mitglied_):
How work is attributed once the person who did it has deleted their account. The record
stays; only the person behind it is gone.

**Instance Operator** (de: _Instanz-Betreiber_):
Whoever runs a Cropstar installation. Configures the instance; is not a Role on any Farm.
_Avoid_: Admin (that is a Role on a Farm), Superuser

## Areas

**Harvest Year** (de: _Erntejahr_):
The year in which a Plot's main crop is harvested; identical to the AMA application year
(_Antragsjahr_). Every Field, Plot and Operation belongs to exactly one Harvest Year,
regardless of the calendar date of the work.
_Avoid_: Season, Wirtschaftsjahr, Kalenderjahr

**Locked Harvest Year** (de: _gesperrtes Erntejahr_):
A Harvest Year an Admin has closed; nothing that refers to it can be changed until an
Admin unlocks it.

**Field** (de: _Feldstück_):
A contiguous area of land as declared to AMA / INVEKOS for one Harvest Year. The same
ground in another year is a different Field; continuity across years is spatial, not by
number.
_Avoid_: Parcel, Plot (a Plot is a part of a Field), Acker

**Plot** (de: _Schlag_):
A part of a Field carrying one crop in one Harvest Year, as declared to AMA / INVEKOS. The
Plot is the unit the simulation model works on.
_Avoid_: Field (a Field contains Plots), Parzelle, Teilfläche

**Land Use** (de: _Nutzungsart_):
What a Field or Plot is declared to AMA as used for: broad for a Field (arable land,
grassland), specific for a Plot (winter rye, green fallow). Identified by its AMA code.
_Avoid_: Crop, Kultur (fallow and grassland are not crops)

**Land Use Category** (de: _Nutzungskategorie_):
The broad group a Plot's Land Use belongs to, such as cereals, legumes, fallow or
grassland, following the European crop taxonomy HCAT.
_Avoid_: Crop group, Fruchtart

**Active Land Use** (de: _aktive Kultur_):
A Land Use the Farm counts as farmed, shown by the filter "Aktive". By default every Land Use
but fallow, landscape elements and other ground; the Farm states otherwise per Land Use. It
narrows views and charts, never a report's figures.
_Avoid_: Cultivated, used

**Declared Area** (de: _beantragte Fläche_):
The area of a Field or Plot as declared to AMA. Cropstar shows it as declared and never
recomputes it from the geometry.
_Avoid_: Size, Fläche (unqualified)

**Area Upload** (de: _Flächen-Upload_):
An Admin bringing a Harvest Year's Fields and Plots into line with the Farm's eAMA export.
Every declared area is assigned to an existing one (the same piece of land, which keeps its
Tasks and Operations) or created as new, without history; existing areas nobody is
assigned to are removed.
_Avoid_: Import (reserved for farmdok), Sync

**Import Batch** (de: _Import-Charge_):
Everything one import from another system (e.g. a farmdok field list) created, recorded
with who imported what and when. Undoing it removes all of it, as long as no Task refers
to it and its Harvest Year is not locked.
_Avoid_: Job, Upload (an Area Upload is not an import)

**Provisional Geometry** (de: _vorläufige Geometrie_):
Geometry a Field or Plot borrows from another Harvest Year because no eAMA export exists for
its own year: an older year imported from farmdok, or the next year started from this year's
Plots and their Crop Plan. An Area Upload for that year replaces it.
_Avoid_: Estimated geometry

**Not Planned Yet** (de: _noch nicht geplant_):
The Land Use of a Plot in a provisionally started Harvest Year whose Crop Plan named none. Not an
AMA Land Use; the Area Upload replaces it with the declared one.

## Work

**Task** (de: _Aufgabe_):
Any piece of work on a Farm that someone intends to do or has done. It may refer to any
number of Fields and Plots, or to none; if it refers to any, they all share one Harvest
Year. A Task recorded after the fact is created as Done. A general Task needs a title; a Task
with an Operation Type may go without one and is then named by its type and the telling
detail of its plan: seed or fertiliser, else implement, material, purpose or product
("Bodenbearbeitung · Grubber", "Düngung · Rindergülle"). A Task is planned for a calendar
week, with an optional due date within it. Operations planned alike on several Plots (type,
Planned Details, week) share one Task.
_Avoid_: Todo, Job, Auftrag

**Status** (de: _Status_):
**Open** (de: _offen_), **Done** (de: _erledigt_) or **Discarded** (de: _verworfen_).
Discarding is reversible; deleting is not, and a deleted Task leaves no trace. A Task
with Operations takes its Status from them: Open while any Operation is Open.

**Stage** (de: _Schritt_; the app shows it as "Status"):
A Farm's own step an Open Task goes through on the board, e.g. Geplant, Offen, In Arbeit;
named and ordered per Farm. Stages say how far the work is, never whether it happened:
that is only Done.
_Avoid_: Phase, Column

**Archived** (de: _archiviert_):
Not on the board any more: Done for over 30 minutes, imported, or Discarded. A view, not a
Status.

**Operation Type** (de: _Maßnahmen-Typ_):
One entry of the list of kinds of work the model and reports understand: tillage,
mechanical weed control, mulching, sowing, fertilisation, harvest. The list is the same
for every Farm. A Task with an Operation Type refers to Plots only, at least one. The
Implement is a detail, never an Operation Type of its own.

**Operation** (de: _Maßnahme_):
The Plot-specific part of a Task that has an Operation Type: one Operation per Plot,
each with its own Status, Planned Details and Actual Details.
_Avoid_: Management event, Measure, Activity

**Planned Details** (de: _Plan-Details_):
What an Operation is intended to apply, in the structured form of its Operation Type
(e.g. Implement and depth, or amount per hectare and unit) plus a free note. Entered once
on the Task and adjustable per Operation. Amounts are always per hectare, never totals.

**Actual Details** (de: _Ist-Details_):
What an Operation really applied, in the same form as the Planned Details. Recorded when
the Operation is Done, defaulting to the Planned Details. Only Actual Details count as
having happened.

**Implement** (de: _Gerät_):
The machine an Operation was done with, e.g. plough, cultivator or tine weeder; chosen
from a fixed list per Operation Type.
_Avoid_: Tool, Maschine

**Farm Input** (de: _Betriebsmittel_):
A fertiliser, seed or other input a Farm uses, kept per Farm. A fertiliser carries its
nutrient contents per unit and where those values come from (standard value, lab analysis
or manufacturer), its origin (own animals, taken over under contract, bought) and organic
evidence as stated, never judged; seed carries the Land Use it is for. Archived instead of
deleted once Operations refer to it.
_Avoid_: Product, Material, Produkt

**Operation Log** (de: _Maßnahmenprotokoll_):
All Done Operations of one Plot, in date order.
_Avoid_: Field record, Schlagkartei

**Activities** (de: _Tätigkeiten_):
A Plot's Open Tasks and its Operation Log together, including the Operations of its Lineage,
shown on the Plot as a spiral (past inside, future outside, undated Tasks at the front) or as a
table. A collective term for display; it is not stored on its own.

**Predecessor** (de: _Vorgänger_):
A Plot of the nearest earlier Harvest Year on the same ground: the area it shares with the Plot
is at least half of the smaller of the two. A split Plot has the one large Predecessor, a
merged Plot several. Stored per Plot and renewed whenever a Harvest Year's areas change; a Plot
without geometry has none.

**Lineage** (de: _Herkunft_):
A Plot's Predecessors and theirs, back through all earlier Harvest Years. It gives the crop
rotation on that ground and the Operations of earlier years.

**Ground Cover** (de: _Bodenbedeckung_):
What the Operations imply about the soil surface of a Plot: a growing crop from sowing, ripening
towards its harvest; stubble after the harvest; bare soil from tillage until the next sowing;
unknown before the first record. Derived and descriptive, never measured.

**Crop Plan** (de: _Anbauplan_):
The Land Use, and optionally the seed, a Farm intends for the ground of a Plot in each of the
next Harvest Years. It is made on a Plot of one Harvest Year and stays with it, so it later shows
what was planned in which year; it describes intent and is never an Operation.
_Avoid_: Fruchtfolgeplan (the rotation is what results on the ground), Recommendation

**Planned Balance** (de: _Saldo inkl. Plan_):
The Field Balance as it would read if a Plot's Open fertilisation Operations were done as
planned, shown beside the balance of what was recorded. Where no harvest is recorded yet, both
assume the same one (the Plot's expected yield, else the Farm's average, else yield level
"mittel"), so they differ only by the planned applications. Never part of a report.

**Standard Rotation** (de: _Standardfruchtfolge_):
A named, repeating sequence of Land Uses a Farm intends to follow, e.g. Kleegras – Kleegras –
Weizen – Soja – Roggen – Hafer. A Farm may keep several, one of them its default; a Plot may be
assigned one. It is where Crop Plan suggestions come from.
_Avoid_: Fruchtfolge (unqualified: that is what actually grew on the ground)

**Base Sequence** (de: _Grundfolge_):
The usual Operation Types for a crop in season order, each with how often and in
which weeks it typically happens, e.g. tillage 1–3×, sowing, mechanical weed control 1–3×,
harvest. The same for every Farm; Implements are not part of it.

**Rotation Break** (de: _Anbaupause_):
The number of Harvest Years that should lie between two cultivations of a crop on the same
ground, kept as data with its source; a source's span keeps both ends ("4–6 Jahre"). Winter and
spring forms count as one crop. Shown as a note with the last year the crop grew there, never as
a verdict.

**Crop Value** (de: _Kulturwert_):
A reference figure per crop for planning a rotation: its Rotation Break, the N effect on the following crop and the average gross margin. Each comes with its
source or is missing, never assumed 0. A Farm may state its own for a crop or one variety of it;
a variety without one follows the crop.
_Avoid_: Ertragswert, Bewertung

**Rotation Note** (de: _Fruchtfolgehinweis_):
A short descriptive note with its source on one crop, or Land Use Category, following another,
e.g. soybean after cereals. Shown only for the crops its source names. Describes consequences;
never rates.

**Suggestion** (de: _Vorschlag_):
A pre-filled Crop Plan entry or Operation shown with where it comes from — the Farm's own
history, a Standard Rotation or a Base Sequence — that exists only once the farmer confirms or
edits it. Never ordered or labelled by how good it is.
_Avoid_: Recommendation, Empfehlung

**Crop Production Log** (de: _Pflanzenbaujournal_):
The report of all Done Operations on a Harvest Year's Plots, from their Actual Details. Equal
work on one day (same Land Use, Operation Type, telling detail, Farm Input and amount) shares a
line across Plots and Tasks. Computed on request, never stored; final once the Harvest Year is
locked.
_Avoid_: Journal (unqualified), Schlagkartei, Operation Log (that is one Plot's)

**Fertilisation Rules** (de: _Düngeregeln_):
The legal values the fertiliser report applies — caps, yield bands, predecessor credits,
removal factors, loss and availability factors, area lists — kept as data with the Harvest
Years they are valid for and their legal source. A changed law is a data change, never a code
change. Where the law gives no value, the rule is "unknown", never 0.

**Field Balance** (de: _Schlagbilanz_):
Per Plot of a Harvest Year: cap, predecessor credit, annually effective N applied, removal by
the harvest and the balance, by NAPV Anlage 3. Every figure carries its inputs and legal
source, or says what is missing. Computed on request, never stored.
_Avoid_: N-Saldo (that is one figure of it), Düngebilanz (unqualified)

**Whole-Farm Report** (de: _Gesamtbetriebliche Aufzeichnungen_):
The farm-level records of NAPV § 8 for a Harvest Year, summed from the Field Balance: area,
manure N ab Lager by category and origin with the 170 kg checks (NAPV and, kept apart, EU
organic), field-applied N with the water-law thresholds, annually effective N, caps per crop
and the farm-wide comparison. Plots not balanced count with their area and what was applied.
Each check reads met, exceeded by how much, or not assessable and why.

**Farm Year Settings** (de: _Betriebseinstellungen_):
What decides which fertilisation rules apply to a Farm in one Harvest Year: organic or not,
ÖPUL measures, livestock, irrigation, the farm seat's KG. A new Harvest Year starts as a copy of
the latest earlier one; each year is changed on its own.

**Yield Level** (de: _Ertragslage_):
The yield band a crop falls in (niedrig, mittel, hoch 1–3); it chooses the cap and, for maize,
the removal factor.

**KG Number** (de: _KG-Nummer_):
The cadastral municipality (Katastralgemeinde) a Field lies in. It decides the legal areas
whose rules apply to the Field, e.g. NAPV Anlage 5.
