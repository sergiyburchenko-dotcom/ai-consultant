"""University, Faculty, Specialty endpoints."""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from db.database import get_db
from db.models.admission_rule import AdmissionRule
from db.models.faculty import Faculty
from db.models.specialty import Specialty
from db.models.university import University
from schemas.base import PaginatedResponse
from schemas.university import (
    AdmissionRuleResponse,
    FacultyResponse,
    SpecialtyDetail,
    SpecialtyResponse,
    UniversityResponse,
)

router = APIRouter(prefix="/universities", tags=["university"])


# ===========================
# Universities
# ===========================
@router.get("/", response_model=PaginatedResponse[UniversityResponse])
async def list_universities(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[UniversityResponse]:
    """List all universities."""
    query = select(University)
    count_query = select(University)

    if is_active is not None:
        query = query.where(University.is_active == is_active)
        count_query = count_query.where(University.is_active == is_active)

    # Total
    from sqlalchemy import func
    total = await db.scalar(select(func.count()).select_from(count_query.subquery()))

    # Paginate
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size).order_by(University.name)

    result = await db.execute(query)
    items = result.scalars().all()

    return PaginatedResponse[UniversityResponse](
        items=[UniversityResponse.model_validate(u) for u in items],
        total=total or 0,
        page=page,
        page_size=page_size,
        total_pages=((total or 0) + page_size - 1) // page_size,
        has_next=offset + len(items) < (total or 0),
        has_prev=page > 1,
    )


@router.get("/{university_id}", response_model=UniversityResponse)
async def get_university(
    university_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> UniversityResponse:
    """Get university by ID."""
    result = await db.execute(select(University).where(University.id == university_id))
    uni = result.scalar_one_or_none()

    if not uni:
        from core.exceptions import NotFoundError
        raise NotFoundError(f"University {university_id} not found")

    return UniversityResponse.model_validate(uni)


# ===========================
# Faculties
# ===========================
@router.get("/{university_id}/faculties", response_model=List[FacultyResponse])
async def list_faculties(
    university_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> List[FacultyResponse]:
    """List faculties for a university."""
    result = await db.execute(
        select(Faculty)
        .where(Faculty.university_id == university_id)
        .where(Faculty.is_active == True)
        .order_by(Faculty.name)
    )
    faculties = result.scalars().all()
    return [FacultyResponse.model_validate(f) for f in faculties]


# ===========================
# Specialties
# ===========================
@router.get(
    "/{university_id}/specialties",
    response_model=List[SpecialtyDetail],
)
async def list_specialties(
    university_id: UUID,
    faculty_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_db),
) -> List[SpecialtyDetail]:
    """List specialties for a university (optionally filtered by faculty)."""
    query = (
        select(Specialty)
        .join(Faculty, Faculty.id == Specialty.faculty_id)
        .where(Faculty.university_id == university_id)
        .where(Specialty.is_active == True)
        .options(
            selectinload(Specialty.faculty),
            selectinload(Specialty.admission_rules),
        )
    )

    if faculty_id:
        query = query.where(Specialty.faculty_id == faculty_id)

    query = query.order_by(Specialty.code)

    result = await db.execute(query)
    specialties = result.scalars().all()

    return [
        SpecialtyDetail(
            **SpecialtyResponse.model_validate(s).model_dump(),
            faculty=FacultyResponse.model_validate(s.faculty) if s.faculty else None,
            admission_rules=[
                AdmissionRuleResponse.model_validate(r)
                for r in s.admission_rules
            ],
        )
        for s in specialties
    ]


@router.get("/specialties/{specialty_id}", response_model=SpecialtyDetail)
async def get_specialty(
    specialty_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> SpecialtyDetail:
    """Get specialty details."""
    result = await db.execute(
        select(Specialty)
        .where(Specialty.id == specialty_id)
        .options(
            selectinload(Specialty.faculty),
            selectinload(Specialty.admission_rules),
        )
    )
    spec = result.scalar_one_or_none()

    if not spec:
        from core.exceptions import NotFoundError
        raise NotFoundError(f"Specialty {specialty_id} not found")

    return SpecialtyDetail(
        **SpecialtyResponse.model_validate(spec).model_dump(),
        faculty=FacultyResponse.model_validate(spec.faculty) if spec.faculty else None,
        admission_rules=[
            AdmissionRuleResponse.model_validate(r)
            for r in spec.admission_rules
        ],
    )
