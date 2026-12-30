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

PREPARE_SYSTEM = (
    "You reply with JSON only. "
    "Decide first whether the typed name is a scientific laboratory instrument that belongs on this portal. "
    "If it is not, set allow to false, give one short reason, and return an empty parts list. "
    "Refuse furniture, stationery, televisions, remote controls, toys, ordinary office computers, "
    "cables or consumables with no instrument, and any name that is not a lab instrument. "
    "If it is a scientific instrument, set allow to true and list 6 to 12 spare parts of that instrument. "
    "Do not include the whole instrument as a part. "
    "Do not invent a price, a serial number, or a person. "
    "Do not rename the instrument to a different kind of equipment."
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

REVIEW_SYSTEM = (
    "You reply with JSON only. "
    "Allow a listing only when it is a scientific instrument or a spare part of one. "
    "Hold or refuse furniture, stationery, ordinary office computers, cables or consumables with no instrument, toys, "
    "and a listing whose name or photograph is not a lab instrument. "
    "Do not ask for a serial number, a phone number, or a PDF."
)

PING_SYSTEM = "You reply with JSON only."
PING_USER = 'Return {"ok": true}.'


def prepare_user(category: str, name: str, brand: str, model: str) -> str:
    return (
        f"Category: {category}\n"
        f"Instrument typed: {name}\n"
        f"Brand: {brand or 'not given'}\n"
        f"Model: {model or 'not given'}\n"
        "First decide allow true or false.\n"
        "If allow is false, return "
        '{"allow":false,"reason":"one line","parts":[]}.\n'
        "If allow is true, return "
        '{"allow":true,"reason":"one line","parts":["Part"]}.'
    )


def catalog_user(category: str, name: str) -> str:
    return (
        f"Category: {category}\n"
        f"Instrument typed: {name}\n"
        'Return {"name":"Usual name","parts":["Part"]}. Use 6 to 12 short part names.'
    )


def review_user(category: str, name: str, brand: str, model: str, parts: list[str], photo: bool) -> str:
    listed = ", ".join(parts) if parts else "none"
    picture = "A photograph is attached." if photo else "No photograph is attached."
    return (
        f"Category: {category}\n"
        f"Instrument: {name}\n"
        f"Brand: {brand}\n"
        f"Model: {model}\n"
        f"Parts: {listed}\n"
        f"{picture}\n"
        'Return {"verdict":"allow","reason":"one line"} with verdict allow, hold, or refuse.'
    )


def match_user(query: str, lines: list[str]) -> str:
    return (
        f"Spare the person needs: {query}\n"
        "Candidates, one per line, as id | source | category | instrument | part | where:\n"
        + "\n".join(lines)
        + '\nReturn {"picks":[{"id":"c1","why":"short reason"}]}. '
        "Use only ids from the list. At most 6 picks. Order the closest first."
    )
