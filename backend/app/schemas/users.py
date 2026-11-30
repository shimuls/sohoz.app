from pydantic import BaseModel, Field


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = None


class AddressCreateRequest(BaseModel):
    label: str | None = None
    division: str
    district: str
    upazila: str
    area: str
    line: str = Field(min_length=3)
    is_default: bool = False


class AddressOut(BaseModel):
    id: str
    label: str | None
    division: str
    district: str
    upazila: str
    area: str
    line: str
    is_default: bool

    model_config = {"from_attributes": True}
