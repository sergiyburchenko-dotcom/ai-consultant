"""Ticket endpoints."""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import get_required_user
from core.exceptions import NotFoundError
from db.database import get_db
from db.models.ticket import Ticket, TicketStatus
from db.models.user import User
from schemas.base import PaginatedResponse
from schemas.ticket import TicketCreate, TicketResponse, TicketUpdate

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("/", response_model=TicketResponse, status_code=201)
async def create_ticket(
    data: TicketCreate,
    db: AsyncSession = Depends(get_db),
    user: Optional[User] = Depends(get_required_user),
) -> TicketResponse:
    """Create a new support ticket."""
    ticket = Ticket(
        subject=data.subject,
        description=data.description,
        priority=data.priority,
        category=data.category,
        tags=data.tags,
        conversation_id=data.conversation_id,
        user_id=user.id if user else None,
    )
    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)
    return TicketResponse.model_validate(ticket)


@router.get("/", response_model=PaginatedResponse[TicketResponse])
async def list_tickets(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[TicketStatus] = None,
    priority: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_required_user),
) -> PaginatedResponse[TicketResponse]:
    """List tickets (admin sees all, user sees own)."""
    from db.models.user import UserRole

    query = select(Ticket)

    if user.role != UserRole.ADMIN:
        query = query.where(Ticket.user_id == user.id)

    if status:
        query = query.where(Ticket.status == status)
    if priority:
        query = query.where(Ticket.priority == priority)

    from sqlalchemy import func
    total = await db.scalar(select(func.count()).select_from(query.subquery()))

    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size).order_by(Ticket.created_at.desc())

    result = await db.execute(query)
    items = result.scalars().all()

    return PaginatedResponse[TicketResponse](
        items=[TicketResponse.model_validate(t) for t in items],
        total=total or 0,
        page=page,
        page_size=page_size,
        total_pages=((total or 0) + page_size - 1) // page_size,
        has_next=offset + len(items) < (total or 0),
        has_prev=page > 1,
    )


@router.get("/{ticket_id}", response_model=TicketResponse)
async def get_ticket(
    ticket_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_required_user),
) -> TicketResponse:
    """Get ticket by ID."""
    from db.models.user import UserRole

    query = select(Ticket).where(Ticket.id == ticket_id)
    if user.role != UserRole.ADMIN:
        query = query.where(Ticket.user_id == user.id)

    result = await db.execute(query)
    ticket = result.scalar_one_or_none()

    if not ticket:
        raise NotFoundError(f"Ticket {ticket_id} not found")

    return TicketResponse.model_validate(ticket)


@router.patch("/{ticket_id}", response_model=TicketResponse)
async def update_ticket(
    ticket_id: UUID,
    data: TicketUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_required_user),
) -> TicketResponse:
    """Update ticket (admin only)."""
    from datetime import datetime, timezone
    from db.models.user import UserRole

    if user.role != UserRole.ADMIN:
        from core.exceptions import AuthorizationError
        raise AuthorizationError("Only admin can update tickets")

    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()

    if not ticket:
        raise NotFoundError(f"Ticket {ticket_id} not found")

    if data.status is not None:
        ticket.status = data.status
        if data.status == TicketStatus.RESOLVED:
            ticket.resolved_at = datetime.now(timezone.utc)
    if data.priority is not None:
        ticket.priority = data.priority
    if data.assigned_to is not None:
        ticket.assigned_to = data.assigned_to
    if data.subject is not None:
        ticket.subject = data.subject
    if data.description is not None:
        ticket.description = data.description
    if data.tags is not None:
        ticket.tags = data.tags

    await db.commit()
    await db.refresh(ticket)
    return TicketResponse.model_validate(ticket)
