from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class TariffOut(BaseModel):
    id: int
    name: str
    sessions: int | None
    days: int
    price: int

    model_config = ConfigDict(from_attributes=True)


class ClientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=67)
    phone: str = Field(min_length=5, max_length=20)


class ClientOut(BaseModel):
    id: int
    name: str
    phone: str

    model_config = ConfigDict(from_attributes=True)


class MembershipCreate(BaseModel):
    tariff_id: int = Field(gt=0)


class MembershipOut(BaseModel):
    id: int
    tariff: TariffOut
    purchased_at: date
    expires_at: date
    visits_left: int | None

    model_config = ConfigDict(from_attributes=True)


class ClientDetail(ClientOut):
    active_membership: MembershipOut | None


class VisitOut(BaseModel):
    id: int
    visited_at: date

    model_config = ConfigDict(from_attributes=True)


class VisitCreated(BaseModel):
    visit_id: int
    visited_at: date
    visits_left: int | None
