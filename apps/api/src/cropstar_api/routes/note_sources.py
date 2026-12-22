"""Where a note or a value comes from, as the API states it."""

from pydantic import BaseModel

from cropstar_api.rotation_knowledge import OWN, Knowledge


class NoteSource(BaseModel):
    citation: str
    url: str
    # Where in the source, e.g. a page or section.
    ref: str
    # A value the Farm entered itself.
    own: bool = False


def note_source(known: Knowledge, source_id: str, ref: str = "") -> NoteSource:
    if source_id == OWN:
        return NoteSource(citation="Eigener Wert des Betriebs", url="", ref="", own=True)
    source = known.sources.get(source_id)
    return NoteSource(
        citation=source.citation if source else source_id,
        url=source.url if source else "",
        ref=ref,
    )
