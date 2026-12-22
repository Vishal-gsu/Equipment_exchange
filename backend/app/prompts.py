"""Every instruction sent to the model.

Search happens in this application first. The model only ranks rows that search
already found. It does not see serial numbers, phone numbers, or a whole PDF.
"""

CATALOG_SYSTEM = (
    "You reply with JSON only. "
    "You name one scientific instrument and the spare parts an institute could offer or need. "
    "Do not include the whole instrument as a part. "
    "Do not invent a price, a serial number, or a person."
)

SUGGEST_SYSTEM = (
    "You reply with JSON only. "
    "A suggestion is not a request and does not certify fit or safety. "
    "Choose only ids from the list. Different instruments do not match. Spelling differences do."
)

MATCH_SYSTEM = (
    "You reply with JSON only. "
    "You rank spare-part candidates already found in two tables: "
    "the catalog, which runs from category to instrument to spare part, "
    "and the live listings, which are parts other institutes offer. "
    "A datasheet line is only a short excerpt, not the whole file. "
    "Choose only ids from the list. "
    "The same spare for the same kind of instrument is a match, including spelling differences. "
    "A different instrument is not a match. "
    "Do not invent a part, an institute, or a price. "
    "A suggestion does not certify fit or safety and does not create a request."
)

PING_SYSTEM = "You reply with JSON only."
PING_USER = 'Return {"ok": true}.'


def catalog_user(category: str, name: str) -> str:
    return (
        f"Category: {category}\n"
        f"Instrument typed: {name}\n"
        'Return {"name":"Usual name","parts":["Part"]}. Use 6 to 12 short part names.'
    )


def match_user(query: str, lines: list[str]) -> str:
    return (
        f"Spare the person needs: {query}\n"
        "Candidates, one per line, as id | source | category | instrument | part | where:\n"
        + "\n".join(lines)
        + '\nReturn {"picks":[{"id":"c1","why":"short reason"}]}. '
        "Use only ids from the list. At most 6 picks. Order the closest first."
    )
