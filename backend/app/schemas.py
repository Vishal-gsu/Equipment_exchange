from pydantic import BaseModel, Field


class EquipmentIn(BaseModel):
    category_id: int
    equipment_name: str
    original_brand: str
    original_model: str
    instrument_revision: str = ""
    serial_number: str
    local_asset_number: str = ""
    operational_status: str = ""
    working_condition: str = ""
    listing_reason: str = ""
    consolidation_opt_in: bool = False
    catalog_model_id: int | None = None
    parts: list[dict] = []
    declaration: bool = False


class NeedIn(BaseModel):
    category_id: int
    equipment_name: str
    original_brand: str
    original_model: str
    instrument_revision: str = ""
    serial_number: str
    local_asset_number: str = ""
    operational_status: str = ""
    working_condition: str = ""
    listing_reason: str = ""
    part_name: str = ""
    catalog_model_id: int | None = None
    catalog_part_id: int | None = None
    parts: list[dict] = []
    note: str
    notify: bool = False
    declaration: bool = False


class CatalogSuggestIn(BaseModel):
    category_id: int
    name: str = Field(max_length=160)


class CatalogPrepareIn(BaseModel):
    category_id: int
    name: str = Field(max_length=160)
    brand: str = Field(default="", max_length=120)
    model: str = Field(default="", max_length=120)


class MatchIn(BaseModel):
    query: str = Field(max_length=160)
    category_id: int | None = None
    ask_model: bool = True


class LlmCheckIn(BaseModel):
    ping: bool = False


class InquiryIn(BaseModel):
    own_equipment_id: int
    spare_part_name: str
    note: str
    need_id: int | None = None


class ReleaseIn(BaseModel):
    send: bool
    note: str = ""


class DecideIn(BaseModel):
    decision: str
    note: str = ""


class DutyIn(BaseModel):
    user_id: int
    role_code: str


class DevLoginIn(BaseModel):
    user_id: int


class LoginIn(BaseModel):
    email: str = Field(max_length=160)
    password: str = Field(max_length=128)
    remember: bool = False


class RegisterIn(BaseModel):
    institute_name: str = Field(max_length=160)
    email: str = Field(max_length=160)
    password: str = Field(max_length=128)
    address: str = Field(default="", max_length=240)
    city: str = Field(default="", max_length=80)
    state: str = Field(default="", max_length=80)
    display_name: str = Field(default="", max_length=160)
    position: str = Field(default="", max_length=120)
    phone: str = Field(default="", max_length=40)
    authority_declaration: bool = False
    terms_accepted: bool = False
    invite_token: str = Field(default="", max_length=200)


class OtpStartIn(BaseModel):
    purpose: str = Field(max_length=16)
    channel: str = Field(max_length=8)
    destination: str = Field(max_length=160)
    email: str = Field(default="", max_length=160)


class OtpVerifyIn(BaseModel):
    purpose: str = Field(max_length=16)
    codes: dict[str, str] = {}
    email: str = Field(default="", max_length=160)
    phone: str = Field(default="", max_length=40)
    password: str = Field(default="", max_length=128)
    remember: bool = False


class ForgotIn(BaseModel):
    email: str = Field(max_length=160)
    channel: str = Field(default="email", max_length=8)


class ResetIn(BaseModel):
    email: str = Field(max_length=160)
    channel: str = Field(default="email", max_length=8)
    code: str = Field(max_length=12)
    password: str = Field(max_length=128)


class ReviewIn(BaseModel):
    reason: str = Field(default="", max_length=400)


class BootstrapIn(BaseModel):
    token: str = Field(max_length=200)
    institute_name: str = Field(max_length=160)
    display_name: str = Field(max_length=160)
    email: str = Field(max_length=160)
    phone: str = Field(default="", max_length=40)
    password: str = Field(max_length=128)


class AcceptInviteIn(BaseModel):
    token: str = Field(max_length=200)
    password: str = Field(max_length=128)


class InviteIn(BaseModel):
    email: str = Field(max_length=160)
    display_name: str = Field(max_length=160)
    phone: str = Field(default="", max_length=40)


class ActiveIn(BaseModel):
    user_id: int
    active: bool
