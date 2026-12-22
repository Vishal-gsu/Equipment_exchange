"""Reference data, and fictional local people so the flows can be walked.

Sample people exist only when SEED_DEMO is on and APP_ENV is not production.
Their shared password is DEMO_PASSWORD. It is not a production credential.
"""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import CatalogModel, CatalogPart, Category, Duty, Equipment, EquipmentPart, Institute, User
from app.security import hash_password

CATEGORIES = [
    ("spectroscopy", "Spectroscopy"),
    ("microscopy", "Microscopy"),
    ("diffraction", "Diffraction"),
    ("vacuum_cryogenics", "Vacuum and cryogenics"),
    ("precision", "Precision measurement"),
    ("other", "Other scientific R and D"),
]

DEMO_PASSWORD = "Northshore-demo-1"
DEMO_EMAILS = (
    "meera@northshore.example",
    "arun@northshore.example",
    "lata@northshore.example",
    "riya@northshore.example",
    "kabir@southridge.example",
    "nisha@southridge.example",
    "dev@southridge.example",
)


# category code, instrument, spare parts, a usual brand, a usual model.
# The form and the catalog page both read this list. Brand and model stay on the listing.
CATALOG = (
    ("diffraction", "Powder XRD", ("X-ray tube", "Detector", "Goniometer", "Sample stage", "Chiller", "High voltage generator", "Slit assembly"), "Rigaku", "MiniFlex"),
    ("diffraction", "Single crystal XRD", ("X-ray tube", "Detector", "Goniometer", "Cryostream"), "Bruker", "D8 Venture"),
    ("spectroscopy", "HPLC system", ("Pump seal", "Column", "Lamp", "Detector", "Injector"), "Agilent", "1260 Infinity"),
    ("spectroscopy", "FTIR spectrometer", ("IR source", "Beamsplitter", "Detector", "Laser"), "Thermo", "Nicolet iS50"),
    ("spectroscopy", "Raman spectrometer", ("Laser", "Detector", "Grating", "Notch filter"), "Horiba", "LabRAM HR"),
    ("spectroscopy", "UV-Vis spectrophotometer", ("Lamp", "Detector", "Monochromator"), "Shimadzu", "UV-1900i"),
    ("spectroscopy", "GC-MS system", ("Column", "Ion source", "Filament", "Detector", "Vacuum pump"), "Agilent", "8890"),
    ("microscopy", "Upright microscope", ("Lamp", "Objective", "Eyepiece", "Camera"), "Olympus", "BX53"),
    ("microscopy", "Scanning electron microscope", ("Electron gun", "Detector", "Aperture", "Stage", "Vacuum pump"), "Zeiss", "EVO 10"),
    ("precision", "Refrigerated centrifuge", ("Rotor", "Motor", "Lid lock", "Compressor"), "Eppendorf", "5810 R"),
    ("precision", "Analytical balance", ("Load cell", "Weighing pan", "Draft shield", "Calibration weight"), "Mettler", "XPR205"),
    ("vacuum_cryogenics", "Turbo pump", ("Seal", "Bearing", "Controller"), "Pfeiffer", "HiPace 80"),
)

SAMPLE_PRICE = {
    "laser": Decimal("25000.00"),
    "detector": Decimal("18000.00"),
    "lamp": Decimal("4500.00"),
    "pump seal": Decimal("3200.00"),
    "ir source": Decimal("8000.00"),
    "rotor": Decimal("12000.00"),
    "seal": Decimal("6000.00"),
}


def _fold(value: str) -> str:
    return " ".join((value or "").lower().split())


def seed_catalog(db: Session) -> None:
    by_code = {row.code: row for row in db.scalars(select(Category)).all()}
    for code, name, parts, _brand, _model in CATALOG:
        category = by_code.get(code)
        if category is None:
            continue
        key = _fold(name)
        model = db.scalar(
            select(CatalogModel).where(CatalogModel.category_id == category.id, CatalogModel.name_key == key)
        )
        if model is None:
            model = CatalogModel(category_id=category.id, name=name, name_key=key)
            db.add(model)
            db.flush()
        have = set(db.scalars(select(CatalogPart.part_key).where(CatalogPart.catalog_model_id == model.id)).all())
        for part_name in parts:
            part_key = _fold(part_name)
            if part_key in have:
                continue
            db.add(CatalogPart(catalog_model_id=model.id, part_name=part_name, part_key=part_key))
            have.add(part_key)
    db.commit()


def link_catalog(db: Session) -> None:
    """Point existing instruments at the catalog when the name already exists."""
    models = db.scalars(select(CatalogModel)).all()
    by_key: dict[str, CatalogModel] = {}
    for model in models:
        by_key.setdefault(model.name_key, model)
    changed = False
    for row in db.scalars(select(Equipment)).all():
        model = by_key.get(_fold(row.equipment_name))
        if model is None:
            continue
        if row.catalog_model_id != model.id or row.category_id != model.category_id:
            row.catalog_model_id = model.id
            row.category_id = model.category_id
            changed = True
        parts = {
            part.part_key: part
            for part in db.scalars(select(CatalogPart).where(CatalogPart.catalog_model_id == model.id)).all()
        }
        for part in db.scalars(select(EquipmentPart).where(EquipmentPart.equipment_id == row.id)).all():
            catalog_part = parts.get(_fold(part.part_name))
            if catalog_part is not None and part.catalog_part_id != catalog_part.id:
                part.catalog_part_id = catalog_part.id
                changed = True
            if part.offered and part.price_inr is None:
                part.price_inr = SAMPLE_PRICE.get(_fold(part.part_name), Decimal("1000.00"))
                changed = True
    if changed:
        db.commit()


def seed_categories(db: Session) -> None:
    existing = set(db.scalars(select(Category.code)).all())
    for code, name in CATEGORIES:
        if code not in existing:
            db.add(Category(code=code, name=name, is_active=True))
    db.commit()


def seed_if_empty(db: Session) -> None:
    settings = get_settings()
    if settings.app_env == "production" or not settings.seed_demo:
        return
    if db.scalar(select(Institute.id).limit(1)):
        return
    north = Institute(name="Northshore Research Institute")
    south = Institute(name="Southridge Technical Institute")
    db.add_all([north, south])
    db.flush()

    people = [
        User(institute_id=north.id, email="meera@northshore.example", display_name="Meera Shah", phone="9800000001", entity="IN"),
        User(institute_id=north.id, email="arun@northshore.example", display_name="Arun Rao", phone="9800000002", entity="member"),
        User(institute_id=north.id, email="lata@northshore.example", display_name="Lata Iyer", phone="9800000003", entity="member"),
        User(institute_id=north.id, email="riya@northshore.example", display_name="Riya Sen", phone="9800000004", entity="member"),
        User(institute_id=south.id, email="kabir@southridge.example", display_name="Kabir Das", phone="9800000011", entity="IN"),
        User(institute_id=south.id, email="nisha@southridge.example", display_name="Nisha Paul", phone="9800000012", entity="member"),
        User(institute_id=south.id, email="dev@southridge.example", display_name="Dev Menon", phone="9800000013", entity="member"),
    ]
    shared_password = hash_password(DEMO_PASSWORD)
    for person in people:
        person.password_hash = shared_password
    db.add_all(people)
    db.flush()
    by_email = {person.email: person for person in people}
    db.add_all(
        [
            Duty(user_id=by_email["arun@northshore.example"].id, institute_id=north.id, role_code="NODAL", assigned_by=by_email["meera@northshore.example"].id),
            Duty(user_id=by_email["lata@northshore.example"].id, institute_id=north.id, role_code="CUSTODIAN", assigned_by=by_email["arun@northshore.example"].id),
            Duty(user_id=by_email["nisha@southridge.example"].id, institute_id=south.id, role_code="NODAL", assigned_by=by_email["kabir@southridge.example"].id),
            Duty(user_id=by_email["dev@southridge.example"].id, institute_id=south.id, role_code="CUSTODIAN", assigned_by=by_email["nisha@southridge.example"].id),
        ]
    )
    spectroscopy = db.scalar(select(Category).where(Category.code == "spectroscopy"))
    microscopy = db.scalar(select(Category).where(Category.code == "microscopy"))
    listed = Equipment(
        institution_id=north.id,
        custodian_user_id=by_email["meera@northshore.example"].id,
        category_id=spectroscopy.id,
        equipment_name="Raman spectrometer",
        original_brand="Horiba",
        original_model="LabRAM HR",
        instrument_revision="Evo",
        serial_number="NS-RAMAN-1001",
        operational_status="down",
        working_condition="not_working",
        publication_status="approved",
        reviewed_by=by_email["meera@northshore.example"].id,
    )
    other = Equipment(
        institution_id=south.id,
        custodian_user_id=by_email["kabir@southridge.example"].id,
        category_id=microscopy.id,
        equipment_name="Upright microscope",
        original_brand="Olympus",
        original_model="BX53",
        serial_number="SR-BX-2002",
        operational_status="operational",
        working_condition="partially_working",
        publication_status="approved",
        reviewed_by=by_email["kabir@southridge.example"].id,
    )
    draft = Equipment(
        institution_id=north.id,
        custodian_user_id=by_email["lata@northshore.example"].id,
        category_id=spectroscopy.id,
        equipment_name="UV-Vis spectrophotometer",
        original_brand="Shimadzu",
        original_model="UV-1900i",
        serial_number="NS-UV-1008",
        operational_status="down",
        working_condition="not_working",
        publication_status="draft",
    )
    db.add_all([listed, other, draft])
    db.flush()
    db.add_all(
        [
            EquipmentPart(equipment_id=listed.id, part_name="Laser", condition_code="faulty"),
            EquipmentPart(equipment_id=listed.id, part_name="Detector", condition_code="working"),
            EquipmentPart(equipment_id=other.id, part_name="Lamp", condition_code="faulty"),
            EquipmentPart(equipment_id=draft.id, part_name="Lamp", condition_code="missing"),
        ]
    )
    db.commit()


# Development sign-in only. One institute admin, one nodal officer, one custodian.
# These institutes are not created in production.
BENCH = (
    {
        "name": "IIT Delhi",
        "admin": ("aditi.shah@iitdelhi.example", "Aditi Shah", "9800000201"),
        "nodal": ("vivek.rao@iitdelhi.example", "Vivek Rao", "9800000202"),
        "custodian": ("meher.iyer@iitdelhi.example", "Meher Iyer", "9800000203"),
        "equipment": ("HPLC system", "Agilent", "1260 Infinity", "IITD-LC-01", "Pump seal"),
    },
    {
        "name": "IIT Bombay",
        "admin": ("rahul.desai@iitbombay.example", "Rahul Desai", "9800000211"),
        "nodal": ("anika.paul@iitbombay.example", "Anika Paul", "9800000212"),
        "custodian": ("farhan.qureshi@iitbombay.example", "Farhan Qureshi", "9800000213"),
        "equipment": ("FTIR spectrometer", "Thermo", "Nicolet iS50", "IITB-FT-01", "IR source"),
    },
    {
        "name": "IIT Madras",
        "admin": ("divya.nair@iitmadras.example", "Divya Nair", "9800000221"),
        "nodal": ("karthik.menon@iitmadras.example", "Karthik Menon", "9800000222"),
        "custodian": ("sara.reddy@iitmadras.example", "Sara Reddy", "9800000223"),
        "equipment": ("Refrigerated centrifuge", "Eppendorf", "5810 R", "IITM-CF-01", "Rotor"),
    },
    {
        "name": "IIT Kanpur",
        "admin": ("neha.gupta@iitkanpur.example", "Neha Gupta", "9800000231"),
        "nodal": ("arjun.mehta@iitkanpur.example", "Arjun Mehta", "9800000232"),
        "custodian": ("priya.nair@iitkanpur.example", "Priya Nair", "9800000233"),
        "equipment": ("GC-MS system", "Agilent", "8890", "IITK-GC-01", "Filament"),
    },
    {
        "name": "IIT Kharagpur",
        "admin": ("ananya.bose@iitkgp.example", "Ananya Bose", "9800000241"),
        "nodal": ("rohan.das@iitkgp.example", "Rohan Das", "9800000242"),
        "custodian": ("isha.sen@iitkgp.example", "Isha Sen", "9800000243"),
        "equipment": ("Scanning electron microscope", "Zeiss", "EVO 10", "IITKGP-SEM-01", "Electron gun"),
    },
)
BENCH_EMAILS = frozenset(
    email
    for institute in BENCH
    for email, _name, _phone in (institute["admin"], institute["nodal"], institute["custodian"])
)
BENCH_ROLE = {}
for _institute in BENCH:
    BENCH_ROLE[_institute["admin"][0]] = "IN"
    BENCH_ROLE[_institute["nodal"][0]] = "NODAL"
    BENCH_ROLE[_institute["custodian"][0]] = "CUSTODIAN"


def ensure_dev_bench(db: Session) -> None:
    settings = get_settings()
    if settings.app_env == "production" or not settings.seed_demo:
        return
    existing = set(db.scalars(select(Institute.name)).all())
    category = db.scalar(select(Category).where(Category.code == "other"))
    shared_password = None
    created = False
    for spec in BENCH:
        if spec["name"] in existing:
            continue
        if shared_password is None:
            shared_password = hash_password(DEMO_PASSWORD)
        created = True
        institute = Institute(name=spec["name"])
        db.add(institute)
        db.flush()
        made = {}
        for key in ("admin", "nodal", "custodian"):
            email, display_name, phone = spec[key]
            person = User(
                institute_id=institute.id,
                email=email,
                display_name=display_name,
                phone=phone,
                entity="IN" if key == "admin" else "member",
                password_hash=shared_password,
            )
            db.add(person)
            db.flush()
            made[key] = person
        db.add_all(
            [
                Duty(
                    user_id=made["nodal"].id,
                    institute_id=institute.id,
                    role_code="NODAL",
                    assigned_by=made["admin"].id,
                ),
                Duty(
                    user_id=made["custodian"].id,
                    institute_id=institute.id,
                    role_code="CUSTODIAN",
                    assigned_by=made["nodal"].id,
                ),
            ]
        )
        name, brand, model, serial, part = spec["equipment"]
        listed = Equipment(
            institution_id=institute.id,
            custodian_user_id=made["admin"].id,
            category_id=category.id,
            equipment_name=name,
            original_brand=brand,
            original_model=model,
            serial_number=serial,
            operational_status="down",
            working_condition="not_working",
            publication_status="approved",
            reviewed_by=made["admin"].id,
        )
        db.add(listed)
        db.flush()
        db.add(EquipmentPart(equipment_id=listed.id, part_name=part, condition_code="faulty"))
    if created:
        db.commit()


def bench_groups(db: Session) -> dict:
    """Development institutes, each with one admin, one nodal officer, one custodian."""
    order = {"IN": 0, "NODAL": 1, "CUSTODIAN": 2}
    grouped: dict[str, list] = {spec["name"]: [] for spec in BENCH}
    users = db.scalars(select(User).where(User.email.in_(BENCH_EMAILS))).all()
    for user in users:
        if not user.is_active:
            continue
        grouped[user.institute.name].append(
            {
                "user_id": user.id,
                "display_name": user.display_name,
                "role": BENCH_ROLE[user.email],
            }
        )
    institutes = []
    for spec in BENCH:
        people = sorted(grouped[spec["name"]], key=lambda person: order[person["role"]])
        if len(people) == 3:
            institutes.append({"name": spec["name"], "people": people})
    return {"institutes": institutes}


def ensure_demo_passwords(db: Session) -> None:
    settings = get_settings()
    if settings.app_env == "production" or not settings.seed_demo:
        return
    shared = None
    changed = False
    for email in DEMO_EMAILS:
        user = db.scalar(select(User).where(User.email == email))
        if user is not None and not user.password_hash:
            if shared is None:
                shared = hash_password(DEMO_PASSWORD)
            user.password_hash = shared
            changed = True
    if changed:
        db.commit()
