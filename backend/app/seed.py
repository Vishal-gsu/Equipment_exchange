"""Reference data, and fictional local people so the flows can be walked.

Sample people exist only when SEED_DEMO is on and APP_ENV is not production.
Their shared password is DEMO_PASSWORD. It is not a production credential.
"""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import (
    CatalogDecision,
    CatalogModel,
    CatalogPart,
    Category,
    Duty,
    Equipment,
    EquipmentPart,
    Institute,
    PartNeed,
    User,
)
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
    ("spectroscopy", "FTIR spectrometer", ("Beamsplitter", "IR source", "Detector", "Laser", "Sample compartment window", "Desiccant cartridge", "Interferometer mirror", "ATR crystal", "KBr window", "Humidity indicator", "Purge regulator", "Electronics board", "Sample holder", "Mirror assembly"), "Thermo", "Nicolet iS50"),
    ("spectroscopy", "GC-MS system", ("Column", "Detector", "Filament", "Ion source", "Vacuum pump", "Ion gauge", "Transfer line heater", "Septum", "Liner", "Electron multiplier", "Quadrupole rods", "Source heater", "Capillary interface", "Filament assembly"), "Agilent", "8890"),
    ("spectroscopy", "HPLC system", ("Column", "Detector", "Injector", "Lamp", "Pump seal", "Check valve", "Piston seal", "Flow cell", "Autosampler needle", "Degasser membrane", "Solvent filter", "Gradient valve", "Pressure sensor", "Column oven heater", "Tubing ferrule"), "Agilent", "1260 Infinity"),
    ("spectroscopy", "Raman spectrometer", ("Detector", "Grating", "Laser", "Notch filter", "Objective lens", "CCD camera", "Spectrograph", "Fiber optic probe", "Sample stage", "Laser power supply", "Filter wheel", "Slit", "Optics bench", "Cooling fan", "Electronics module"), "Horiba", "LabRAM HR"),
    ("spectroscopy", "UV-Vis spectrophotometer", ("Detector", "Lamp", "Monochromator", "Deuterium lamp", "Tungsten lamp", "Cuvette holder", "Photomultiplier tube", "Beam splitter", "Slit assembly", "Sample compartment", "Wavelength drive motor", "Electronics board", "Filter", "Light source assembly", "Reference beam optics"), "Shimadzu", "UV-1900i"),
    ("spectroscopy", "Atomic absorption spectrometer", ("Hollow cathode lamp", "Deuterium lamp", "Nebulizer", "Burner head", "Graphite tube", "Spray chamber", "Monochromator", "Detector", "Gas regulator", "Igniter", "Electrode", "Atomizer", "Optical bench", "Flame sensor", "Autosampler probe"), "Shimadzu", "AA-7000"),
    ("spectroscopy", "ICP-OES system", ("Torch", "Nebulizer", "Spray chamber", "RF coil", "Detector", "Peristaltic pump tubing", "Argon filter", "Optics window", "Plasma generator", "Autosampler probe", "Drain tube", "Injector", "Coolant system", "Electronics board", "Lens"), "Thermo", "iCAP 7000"),
    ("spectroscopy", "NMR spectrometer", ("Probe", "Magnet shim coil", "RF amplifier", "Console electronics", "Sample spinner", "Lock channel", "Gradient coil", "Temperature controller", "RF filter", "Preamplifier", "Shim power supply", "Sample lift", "Detector", "Magnet dewar", "Cryoprobe insert"), "Bruker", "Avance"),
    ("spectroscopy", "Fluorescence spectrophotometer", ("Xenon lamp", "Detector", "Monochromator", "Excitation monochromator", "Emission monochromator", "Sample compartment", "PMT detector", "Filter wheel", "Optics bench", "Electronics board", "Cuvette holder", "Slit", "Cooling system", "Reference channel", "Photodiode"), "Horiba", "FluoroMax"),
    ("spectroscopy", "XPS system", ("X-ray source", "Electron analyzer", "Detector", "Ion gun", "Sample stage", "Vacuum pump", "Charge neutralizer", "Entrance slit", "Lens system", "Electronics board", "High voltage supply", "Sample holder", "Flood gun", "Energy analyzer", "Transfer lens"), "Thermo", "K-Alpha"),
    ("microscopy", "Scanning electron microscope", ("Aperture", "Detector", "Electron gun", "Stage", "Vacuum pump", "Filament", "Wehnelt cylinder", "Column lens", "Scan coil", "Sample holder", "High voltage cable", "Ion pump", "Stage motor", "Electronics board", "Aperture holder"), "Zeiss", "EVO 10"),
    ("microscopy", "Transmission electron microscope", ("Electron gun", "Objective lens", "Condenser lens", "Detector", "Aperture", "Stage", "Vacuum pump", "Filament", "Sample holder", "Camera", "High voltage supply", "Ion pump", "Lens current regulator", "Goniometer", "Column"), "JEOL", "JEM-2100"),
    ("microscopy", "Upright microscope", ("Camera", "Eyepiece", "Lamp", "Objective", "Condenser", "Stage", "Nosepiece", "Focus knob", "Illuminator", "Filter cube", "Dichroic mirror", "Polarizer", "Analyzer", "Lamp housing", "Objective turret"), "Olympus", "BX53"),
    ("microscopy", "Confocal microscope", ("Laser", "Detector", "Objective", "Dichroic mirror", "Pinhole", "Galvo scanner", "Photomultiplier tube", "Filter set", "Stage", "Electronics board", "Cooling system", "Beam expander", "Aperture", "Camera", "Sample holder"), "Zeiss", "LSM 880"),
    ("microscopy", "Atomic force microscope", ("Cantilever", "Tip", "Laser", "Photodetector", "Piezo scanner", "Stage", "Electronics controller", "Force sensor", "Sample holder", "Feedback electronics", "Approach motor", "Optics module", "Vibration isolation", "Head assembly", "Probe holder"), "Bruker", "Dimension Icon"),
    ("microscopy", "Fluorescence microscope", ("Lamp", "Filter cube", "Dichroic mirror", "Objective", "Camera", "Excitation filter", "Emission filter", "Stage", "Condenser", "Illuminator", "Nosepiece", "Electronics board", "Cooling fan", "Sample holder", "Eyepiece"), "Nikon", "Eclipse Ni"),
    ("microscopy", "Inverted microscope", ("Objective", "Camera", "Stage", "Condenser", "Lamp", "Filter cube", "Dichroic mirror", "Nosepiece", "Focus mechanism", "Illuminator", "Sample holder", "Electronics board", "Cooling system", "Polarizer", "Analyzer"), "Olympus", "IX73"),
    ("microscopy", "Stereo microscope", ("Objective", "Eyepiece", "Lamp", "Zoom lens", "Stage", "Illuminator", "Camera", "Focus knob", "Electronics board", "Filter", "Sample holder", "Power supply", "Mirror", "Light guide", "Base"), "Olympus", "SZX16"),
    ("diffraction", "Powder XRD", ("X-ray tube", "Detector", "Goniometer", "Chiller", "High voltage generator", "Sample stage", "Slit assembly", "Beam stop", "Monochromator", "Cooling unit", "Electronics board", "Filter", "Stage motor", "Collimator", "Sample holder"), "Rigaku", "MiniFlex"),
    ("diffraction", "Single crystal XRD", ("X-ray tube", "Detector", "Goniometer", "Cryostream", "High voltage generator", "Sample stage", "Slit", "Beam stop", "Cooling unit", "Electronics board", "Monochromator", "Stage motor", "Collimator", "Filter wheel", "Sample holder"), "Bruker", "D8 Venture"),
    ("diffraction", "X-ray Diffractometer", ("X-ray tube", "Detector", "Goniometer", "High-voltage supply", "Sample stage", "Slits", "Beam stop", "Collimator", "Cooling unit", "Electronics", "Filter wheel", "Monochromator", "Stage motor", "Sample holder", "Chiller"), "Panalytical", "XPert3"),
    ("diffraction", "Thin film XRD system", ("X-ray tube", "Detector", "Goniometer", "High voltage generator", "Sample stage", "Slit assembly", "Beam stop", "Monochromator", "Cooling unit", "Electronics board", "Collimator", "Stage motor", "Filter", "Chiller", "Sample holder"), "Rigaku", "SmartLab"),
    ("diffraction", "SAXS system", ("X-ray tube", "Detector", "Beam stop", "Collimator", "Sample stage", "Cooling unit", "High voltage generator", "Electronics board", "Slit", "Monochromator", "Stage motor", "Filter", "Sample holder", "Chiller", "Optics bench"), "Anton Paar", "SAXSpoint"),
    ("diffraction", "High-resolution XRD system", ("X-ray tube", "Detector", "Goniometer", "High voltage generator", "Sample stage", "Slit assembly", "Beam stop", "Monochromator", "Cooling unit", "Electronics board", "Collimator", "Stage motor", "Filter", "Chiller", "Sample holder"), "Panalytical", "XPert Pro"),
    ("diffraction", "Glancing incidence XRD system", ("X-ray tube", "Detector", "Goniometer", "High voltage generator", "Sample stage", "Slit", "Beam stop", "Monochromator", "Cooling unit", "Electronics board", "Collimator", "Stage motor", "Filter", "Chiller", "Sample holder"), "Bruker", "D8 Discover"),
    ("diffraction", "WAXS system", ("X-ray tube", "Detector", "Beam stop", "Collimator", "Sample stage", "Cooling unit", "High voltage generator", "Electronics board", "Slit", "Monochromator", "Stage motor", "Filter", "Sample holder", "Chiller", "Optics bench"), "Xenocs", "Xeuss"),
    ("vacuum_cryogenics", "Turbo pump", ("Bearing", "Controller", "Seal", "Rotor", "Stator", "Foreline adapter", "Cooling fan", "Electronics board", "Inlet flange", "Outlet flange", "Oil mist filter", "Vibration damper", "Power supply", "Sensor", "Housing"), "Pfeiffer", "HiPace 80"),
    ("vacuum_cryogenics", "Rotary vane pump", ("Vane", "Seal", "Rotor", "Stator", "Exhaust filter", "Inlet valve", "Outlet valve", "Oil mist filter", "Coupling", "Motor", "Bearing", "Housing", "Sight glass", "Gas ballast valve"), "Edwards", "RV12"),
    ("vacuum_cryogenics", "Cryostat", ("Sample holder", "Heat exchanger", "Vacuum jacket", "Temperature sensor", "Heater", "Radiation shield", "Vacuum valve", "Transfer line", "Electronics controller", "Window", "O-ring seal", "Pump port", "Cold head", "Insulator", "Mounting flange"), "Oxford", "Optistat"),
    ("vacuum_cryogenics", "Closed-cycle cryocooler", ("Cold head", "Compressor", "Flexible line", "Temperature sensor", "Heater", "Heat exchanger", "Vacuum jacket", "Electronics controller", "Seal", "Valve", "Filter", "Oil separator", "Motor", "Mounting flange", "Radiation shield"), "Sumitomo", "RDK-408"),
    ("vacuum_cryogenics", "Helium compressor", ("Compressor", "Heat exchanger", "Filter", "Oil separator", "Valve", "Cooling fan", "Electronics board", "Pressure sensor", "Seal", "Coupling", "Motor", "Housing", "Sight glass", "Relief valve", "Transfer line"), "Sumitomo", "F-70"),
    ("vacuum_cryogenics", "Vacuum chamber", ("Viewport", "Flange", "O-ring seal", "Valve", "Feedthrough", "Sample stage", "Heater", "Temperature sensor", "Pump port", "Window", "Mounting bracket", "Electronics port", "Shield", "Gasket", "Port cover"), "Hind High Vacuum", "VC-450"),
    ("vacuum_cryogenics", "Ion pump", ("Anode", "Cathode", "Magnet", "Controller", "High voltage supply", "Inlet flange", "Electronics board", "Sensor", "Housing", "Insulator", "Feedthrough", "Seal", "Mounting flange", "Filter", "Power supply"), "Agilent", "VacIon"),
    ("vacuum_cryogenics", "Diffusion pump", ("Boiler", "Jet assembly", "Cooling coil", "Inlet flange", "Outlet flange", "Heater", "Electronics board", "Baffle", "Valve", "Seal", "Housing", "Sight glass", "Sensor", "Mounting flange"), "Hind High Vacuum", "DP-300"),
    ("precision", "Analytical balance", ("Calibration weight", "Draft shield", "Load cell", "Weighing pan", "Electronics board", "Display", "Power supply", "Leveling foot", "Sensor", "Housing", "Interface cable", "Anti-static kit", "Temperature sensor", "Keypad", "Mounting plate"), "Mettler", "XPR205"),
    ("precision", "Refrigerated centrifuge", ("Compressor", "Lid lock", "Motor", "Rotor", "Electronics board", "Temperature sensor", "Cooling coil", "Bearing", "Seal", "Drive belt", "Display", "Power supply", "Speed sensor", "Housing", "Imbalance detector"), "Eppendorf", "5810 R"),
    ("precision", "pH meter", ("pH electrode", "Reference electrode", "Electronics board", "Display", "Temperature sensor", "Power supply", "Cable", "Housing", "Keypad", "Interface port", "Battery", "Probe holder", "Sensor", "Mounting bracket"), "Eutech", "pH 700"),
    ("precision", "Potentiostat", ("Working electrode", "Reference electrode", "Counter electrode", "Electronics board", "Current amplifier", "Voltage amplifier", "Display", "Power supply", "Cable", "Housing", "Interface port", "Temperature sensor", "Cell holder", "Sensor", "Mounting plate"), "Metrohm", "Autolab"),
    ("precision", "Dynamic light scattering system", ("Laser", "Detector", "Correlator", "Sample cell", "Electronics board", "Optics bench", "Temperature controller", "Stage", "Filter", "Power supply", "Cooling system", "Sample holder", "Beam expander", "Photodiode", "Mounting flange"), "Malvern", "Zetasizer"),
    ("precision", "Particle size analyzer", ("Laser", "Detector", "Optics bench", "Sample cell", "Electronics board", "Dispersion unit", "Pump", "Stage", "Filter", "Power supply", "Cooling fan", "Sample holder", "Beam expander", "Photodiode", "Mounting plate"), "Malvern", "Mastersizer"),
    ("precision", "Conductivity meter", ("Conductivity probe", "Electronics board", "Display", "Temperature sensor", "Power supply", "Cable", "Housing", "Keypad", "Interface port", "Calibration cell", "Sensor", "Mounting bracket", "Battery", "Probe holder", "Connector"), "Eutech", "CON 700"),
    ("precision", "Viscometer", ("Spindle", "Motor", "Electronics board", "Display", "Temperature sensor", "Power supply", "Bearing", "Housing", "Keypad", "Sample cup", "Sensor", "Mounting plate", "Coupling", "Speed sensor", "Interface port"), "Brookfield", "DV2T"),
    ("other", "Laminar airflow cabinet", ("HEPA filter", "Pre-filter", "Blower", "Motor", "UV lamp", "Electronics board", "Control panel", "Pressure gauge", "Light", "Seal", "Housing", "Filter housing", "Speed controller", "Sensor", "Mounting frame"), "Labline", "LAF-4"),
    ("other", "Autoclave", ("Heater", "Pressure sensor", "Temperature sensor", "Safety valve", "Door seal", "Electronics board", "Display", "Steam generator", "Valve", "Gauge", "Lid lock", "Housing", "Thermocouple", "Controller", "Drain valve"), "Equitron", "SLEFA"),
    ("other", "BOD incubator", ("Compressor", "Heater", "Temperature sensor", "Fan", "Electronics board", "Display", "Door seal", "Thermostat", "Cooling coil", "Power supply", "Housing", "Light", "Controller", "Humidity sensor", "Mounting plate"), "Remi", "CI-10"),
    ("other", "Probe sonicator", ("Probe tip", "Converter", "Generator", "Horn", "Electronics board", "Cable", "Cooling system", "Power supply", "Housing", "Amplitude control", "Sensor", "Mounting clamp", "Seal", "Display", "Interface port"), "Sonics", "Vibra-Cell"),
    ("other", "Milli-Q water system", ("RO membrane", "Polishing cartridge", "UV lamp", "Final filter", "Pump", "Electronics board", "Conductivity sensor", "Display", "Valve", "Housing", "Pressure regulator", "Pre-filter", "Reservoir", "Sensor", "Mounting bracket"), "Merck", "Milli-Q IQ"),
    ("other", "Rotary evaporator", ("Rotating flask", "Condenser", "Vacuum seal", "Motor", "Heating bath", "Electronics board", "Vacuum pump", "Receiving flask", "Temperature sensor", "Display", "Seal", "Housing", "Valve", "Coupling", "Controller"), "Buchi", "R-300"),
    ("other", "Muffle furnace", ("Heating element", "Thermocouple", "Temperature controller", "Door seal", "Electronics board", "Display", "Insulation", "Power supply", "Housing", "Sensor", "Mounting plate", "Valve", "Gauge", "Fan", "Controller"), "Nabertherm", "LHT"),
    ("other", "Glove box", ("Glove", "Vacuum pump", "Pressure sensor", "Gas purifier", "Electronics board", "Display", "Valve", "Seal", "Housing", "Transfer chamber", "Sensor", "Mounting flange", "Filter", "Controller", "Window"), "Jacomex", "GP Campus"),
    ("other", "Lyophilizer", ("Vacuum pump", "Condenser", "Shelf", "Temperature sensor", "Electronics board", "Display", "Valve", "Seal", "Housing", "Controller", "Sensor", "Mounting plate", "Heater", "Gauge", "Door lock"), "Labconco", "FreeZone"),
    ("other", "PCR thermal cycler", ("Heating block", "Peltier element", "Temperature sensor", "Lid heater", "Electronics board", "Display", "Power supply", "Fan", "Housing", "Controller", "Sensor", "Mounting plate", "Seal", "Cable", "Interface port"), "Bio-Rad", "T100"),
    ("spectroscopy", "EPR spectrometer", ("Microwave bridge", "Resonator", "Magnet", "Detector", "Modulation coil", "Cryostat insert", "Sample tube", "Electronics board", "Power supply", "Temperature sensor", "Field controller", "Cavity", "Waveguide", "Cooling system", "Lock-in amplifier"), "Bruker", "EMXplus"),
    ("spectroscopy", "LC-MS system", ("Column", "Detector", "Ion source", "Vacuum pump", "Electrospray needle", "Mass analyzer", "Roughing pump", "Transfer capillary", "Electronics board", "Solvent filter", "Degasser", "Autosampler needle", "Pressure sensor", "Ion gauge", "Source heater"), "Agilent", "6470"),
    ("spectroscopy", "MALDI-TOF system", ("Laser", "Detector", "Sample plate", "Ion source", "Vacuum pump", "Reflectron", "Electronics board", "High voltage supply", "Delay line", "Cooling system", "Stage", "Optics bench", "Sample holder", "Power supply", "Sensor"), "Bruker", "Autoflex"),
    ("spectroscopy", "CHN analyzer", ("Combustion tube", "Reduction tube", "Detector", "Autosampler", "Furnace", "Electronics board", "Oxygen supply valve", "Carrier gas regulator", "Sample boat", "Thermocouple", "Balance", "Cooling system", "Filter", "Power supply", "Housing"), "Elementar", "Vario EL"),
    ("microscopy", "Optical profilometer", ("Laser", "Detector", "Objective", "Stage", "Interferometer", "Electronics board", "Optics bench", "Sample holder", "Focus motor", "Camera", "Filter", "Power supply", "Cooling fan", "Mounting plate", "Sensor"), "Bruker", "ContourGT"),
    ("vacuum_cryogenics", "Scroll pump", ("Scroll tip", "Seal", "Motor", "Bearing", "Inlet valve", "Outlet valve", "Electronics board", "Cooling fan", "Housing", "Coupling", "Filter", "Sensor", "Power supply", "Mounting flange", "Oil-free chamber"), "Edwards", "nXDS15"),
    ("precision", "TGA system", ("Furnace", "Balance", "Thermocouple", "Sample pan", "Electronics board", "Temperature controller", "Gas flow controller", "Heater", "Display", "Power supply", "Cooling system", "Housing", "Sensor", "Sample holder", "Purge line"), "TA Instruments", "Q500"),
    ("precision", "DSC system", ("Furnace", "Sample pan", "Reference pan", "Thermocouple", "Electronics board", "Temperature controller", "Cooling system", "Heater", "Display", "Power supply", "Housing", "Sensor", "Lid", "Seal", "Gas flow controller"), "TA Instruments", "Q2000"),
    ("precision", "Rheometer", ("Spindle", "Motor", "Temperature controller", "Electronics board", "Bearing", "Display", "Power supply", "Sample cup", "Sensor", "Housing", "Coupling", "Speed sensor", "Cooling system", "Mounting plate", "Interface port"), "Anton Paar", "MCR 302"),
    ("precision", "Surface area analyzer", ("Sample tube", "Vacuum pump", "Pressure sensor", "Electronics board", "Degasser", "Temperature controller", "Valve", "Display", "Housing", "Sensor", "Cooling system", "Sample holder", "Power supply", "Mounting flange", "Gas regulator"), "Micromeritics", "ASAP 2020"),
    ("other", "CO2 incubator", ("CO2 sensor", "Temperature sensor", "Heater", "Fan", "Electronics board", "Display", "Door seal", "Humidity sensor", "Gas regulator", "Power supply", "Housing", "Controller", "Water pan", "Alarm", "Mounting plate"), "Thermo", "Heracell"),
    ("other", "Shaker incubator", ("Motor", "Temperature sensor", "Heater", "Fan", "Electronics board", "Display", "Platform", "Door seal", "Speed controller", "Power supply", "Housing", "Controller", "Sensor", "Mounting plate", "Cooling system"), "Eppendorf", "Innova 44"),
    ("other", "Thermal evaporator", ("Evaporation source", "Substrate holder", "Vacuum pump", "Thickness monitor", "Electronics board", "Heater", "Power supply", "Shutter", "Cooling system", "Housing", "Sensor", "Stage", "Valve", "Mounting flange", "Controller"), "Hind High Vacuum", "TE-300"),
    ("other", "Spin coater", ("Chuck", "Motor", "Electronics board", "Display", "Speed controller", "Vacuum pump", "Housing", "Power supply", "Sensor", "Lid", "Seal", "Mounting plate", "Controller", "Interface port", "Bearing"), "Apex", "NXG"),
    ("other", "Hot air oven", ("Heater", "Temperature sensor", "Fan", "Electronics board", "Display", "Door seal", "Thermostat", "Power supply", "Housing", "Controller", "Sensor", "Mounting plate", "Insulation", "Timer", "Gauge"), "Labline", "HO-45"),
    ("other", "Fume hood", ("Blower", "Motor", "Sash", "Filter", "Electronics board", "Airflow sensor", "Light", "Power supply", "Housing", "Controller", "Seal", "Mounting frame", "Alarm", "Damper", "Exhaust duct"), "Labline", "FH-6"),
    ("other", "Fermentor", ("Agitator", "Temperature sensor", "pH sensor", "DO sensor", "Heater", "Electronics board", "Display", "Valve", "Pump", "Housing", "Controller", "Seal", "Cooling jacket", "Power supply", "Sample port"), "Scigenics", "BioSpin"),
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


def _merge_catalog_model(db: Session, source: CatalogModel, target: CatalogModel) -> None:
    for equipment in db.scalars(select(Equipment).where(Equipment.catalog_model_id == source.id)).all():
        equipment.catalog_model_id = target.id
    target_parts = {
        part.part_key: part
        for part in db.scalars(select(CatalogPart).where(CatalogPart.catalog_model_id == target.id)).all()
    }
    for part in list(db.scalars(select(CatalogPart).where(CatalogPart.catalog_model_id == source.id)).all()):
        existing = target_parts.get(part.part_key)
        if existing is None:
            part.catalog_model_id = target.id
            target_parts[part.part_key] = part
            continue
        for row in db.scalars(select(EquipmentPart).where(EquipmentPart.catalog_part_id == part.id)).all():
            row.catalog_part_id = existing.id
        for row in db.scalars(select(PartNeed).where(PartNeed.catalog_part_id == part.id)).all():
            row.catalog_part_id = existing.id
        db.delete(part)
    db.flush()
    db.delete(source)
    db.flush()


def repair_catalog_keys(db: Session) -> None:
    """Old per-letter suggestions stored a typed fragment as the catalog key."""
    models = list(db.scalars(select(CatalogModel).order_by(CatalogModel.id)).all())
    by_pair = {(row.category_id, row.name_key): row for row in models}
    for model in models:
        expected = _fold(model.name)[:160]
        if not expected or model.name_key == expected:
            continue
        canonical = by_pair.get((model.category_id, expected))
        if canonical is None or canonical.id == model.id:
            old_key = model.name_key
            model.name_key = expected
            by_pair.pop((model.category_id, old_key), None)
            by_pair[(model.category_id, expected)] = model
            continue
        _merge_catalog_model(db, model, canonical)
        by_pair.pop((model.category_id, model.name_key), None)
    db.flush()
    decisions = list(db.scalars(select(CatalogDecision).order_by(CatalogDecision.id)).all())
    by_decision = {(row.category_id, row.name_key): row for row in decisions}
    for row in decisions:
        expected = _fold(row.name)[:160]
        if not expected or row.name_key == expected:
            continue
        other = by_decision.get((row.category_id, expected))
        if other is None:
            old_key = row.name_key
            row.name_key = expected
            by_decision.pop((row.category_id, old_key), None)
            by_decision[(row.category_id, expected)] = row
        else:
            db.delete(row)
    db.flush()


def seed_catalog(db: Session) -> None:
    repair_catalog_keys(db)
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
        decided = db.scalar(
            select(CatalogDecision).where(
                CatalogDecision.category_id == category.id,
                CatalogDecision.name_key == key,
            )
        )
        if decided is None:
            db.add(
                CatalogDecision(
                    category_id=category.id,
                    name=name,
                    name_key=key,
                    allowed=True,
                    reason="Seeded catalog instrument.",
                )
            )
    db.flush()
    refused = {
        (item.category_id, _fold(item.equipment_name))
        for item in db.scalars(select(Equipment).where(Equipment.review_status == "refused")).all()
    }
    for model in db.scalars(select(CatalogModel)).all():
        decided = db.scalar(
            select(CatalogDecision).where(
                CatalogDecision.category_id == model.category_id,
                CatalogDecision.name_key == model.name_key,
            )
        )
        if decided is not None:
            continue
        blocked = (model.category_id, model.name_key) in refused
        db.add(
            CatalogDecision(
                category_id=model.category_id,
                name=model.name,
                name_key=model.name_key,
                allowed=not blocked,
                reason="This equipment is not listed on this portal." if blocked else "Already in the catalog.",
            )
        )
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
