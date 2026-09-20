"""University, Faculty, Specialty schemas."""

from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import Field

from schemas.base import BaseSchema, TimestampSchema


# ===========================
# University
# ===========================
class UniversityBase(BaseSchema):
    name: str = Field(..., max_length=255)
    short_name: str | None = Field(None, max_length=50)
    description: str | None = None
    address: str | None = None
    website: str | None = None
    email: str | None = None
    phone: str | None = None
    logo_url: str | None = None


class UniversityCreate(UniversityBase):
    pass


class UniversityUpdate(BaseSchema):
    name: str | None = None
    short_name: str | None = None
    description: str | None = None
    address: str | None = None
    website: str | None = None
    email: str | None = None
    phone: str | None = None
    logo_url: str | None = None
    is_active: bool | None = None


class UniversityResponse(UniversityBase, TimestampSchema):
    id: UUID
    is_active: bool


# ===========================
# Faculty
# ===========================
class FacultyBase(BaseSchema):
    name: str = Field(..., max_length=255)
    short_name: str | None = None
    description: str | None = None
    dean_name: str | None = None
    dean_email: str | None = None
    dean_phone: str | None = None
    website: str | None = None


class FacultyCreate(FacultyBase):
    university_id: UUID


class FacultyResponse(FacultyBase, TimestampSchema):
    id: UUID
    university_id: UUID
    is_active: bool


# ===========================
# Specialty
# ===========================
class SpecialtyBase(BaseSchema):
    code: str = Field(..., max_length=20)
    name: str = Field(..., max_length=255)
    degree_level: str | None = None
    duration_years: int | None = None
    description: str | None = None
    career_prospects: str | None = None
    subjects: list[str] = []


class SpecialtyCreate(SpecialtyBase):
    faculty_id: UUID


class SpecialtyResponse(SpecialtyBase, TimestampSchema):
    id: UUID
    faculty_id: UUID
    is_active: bool


# ===========================
# Admission Rule
# ===========================
class AdmissionRuleBase(BaseSchema):
    academic_year: str = Field(..., max_length=9, pattern=r"^\d{4}-\d{4}$")
    application_start_date: date | None = None
    application_end_date: date | None = None
    contract_payment_deadline: date | None = None
    min_score: int | None = None
    budget_places: int = 0
    contract_places: int = 0
    tuition_fee_uah: Decimal | None = None
    documents_required: list[str] = []
    submission_channels: list[str] = []
    notes: str | None = None


class AdmissionRuleCreate(AdmissionRuleBase):
    university_id: UUID
    specialty_id: UUID


class AdmissionRuleResponse(AdmissionRuleBase, TimestampSchema):
    id: UUID
    university_id: UUID
    specialty_id: UUID


# ===========================
# Combined views
# ===========================
class SpecialtyDetail(SpecialtyResponse):
    """Specialty with faculty and admission rules."""

    faculty: FacultyResponse | None = None
    admission_rules: list[AdmissionRuleResponse] = []
