"""University, Faculty, Specialty schemas."""
from datetime import date
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import Field

from schemas.base import BaseSchema, TimestampSchema


# ===========================
# University
# ===========================
class UniversityBase(BaseSchema):
    name: str = Field(..., max_length=255)
    short_name: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = None
    address: Optional[str] = None
    website: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    logo_url: Optional[str] = None


class UniversityCreate(UniversityBase):
    pass


class UniversityUpdate(BaseSchema):
    name: Optional[str] = None
    short_name: Optional[str] = None
    description: Optional[str] = None
    address: Optional[str] = None
    website: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    logo_url: Optional[str] = None
    is_active: Optional[bool] = None


class UniversityResponse(UniversityBase, TimestampSchema):
    id: UUID
    is_active: bool


# ===========================
# Faculty
# ===========================
class FacultyBase(BaseSchema):
    name: str = Field(..., max_length=255)
    short_name: Optional[str] = None
    description: Optional[str] = None
    dean_name: Optional[str] = None
    dean_email: Optional[str] = None
    dean_phone: Optional[str] = None
    website: Optional[str] = None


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
    degree_level: Optional[str] = None
    duration_years: Optional[int] = None
    description: Optional[str] = None
    career_prospects: Optional[str] = None
    subjects: List[str] = []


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
    application_start_date: Optional[date] = None
    application_end_date: Optional[date] = None
    contract_payment_deadline: Optional[date] = None
    min_score: Optional[int] = None
    budget_places: int = 0
    contract_places: int = 0
    tuition_fee_uah: Optional[Decimal] = None
    documents_required: List[str] = []
    submission_channels: List[str] = []
    notes: Optional[str] = None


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

    faculty: Optional[FacultyResponse] = None
    admission_rules: List[AdmissionRuleResponse] = []
