from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies import Principal, current_principal
from app.models import StaffMember
from app.schemas import StaffCreate, StaffOut, StaffUpdate

router = APIRouter(prefix="/staff", tags=["staff"])


@router.get("", response_model=list[StaffOut])
def list_staff(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> list[StaffMember]:
    return list(db.scalars(
        select(StaffMember).where(StaffMember.business_id == principal.business_id)
        .order_by(StaffMember.full_name).limit(limit).offset(offset)
    ))


@router.post("", response_model=StaffOut, status_code=201)
def create_staff(
    payload: StaffCreate,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> StaffMember:
    staff = StaffMember(business_id=principal.business_id, **payload.model_dump())
    db.add(staff)
    db.commit()
    db.refresh(staff)
    return staff


@router.patch("/{staff_id}", response_model=StaffOut)
def update_staff(
    staff_id: str,
    payload: StaffUpdate,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> StaffMember:
    staff = db.scalar(select(StaffMember).where(
        StaffMember.id == staff_id, StaffMember.business_id == principal.business_id
    ))
    if staff is None:
        raise HTTPException(status_code=404, detail="Staff member not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(staff, key, value)
    db.commit()
    db.refresh(staff)
    return staff

