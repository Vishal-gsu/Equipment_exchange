from pydantic import BaseModel, Field


class EquipmentIn(BaseModel):
    category_id: int
    equipment_name: str
    original_brand: str
    original_model: str
    instrument_revision: str = ""
    serial_number: str
    local_asset_number: str = ""
    operational_status: str
    working_condition: str
    consolidation_opt_in: bool = False
    catalog_model_id: int | None = None
    parts: list[dict] = []


class NeedIn(BaseModel):
    category_id: int
    equipment_name: str
    original_brand: str
    original_model: str
    instrument_revision: str = ""
    serial_number: str
    local_asset_number: str = ""
    operational_status: str
    working_condition: str
    part_name: str
    catalog_model_id: int | None = None
    catalog_part_id: int | None = None
    note: str
    notify: bool = False


class CatalogSuggestIn(BaseModel):
    category_id: int
    name: str = Field(max_length=160)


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


class RegisterIn(BaseModel):
    institute_name: str = Field(max_length=160)
    email: str = Field(max_length=160)
    password: str = Field(max_length=128)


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
