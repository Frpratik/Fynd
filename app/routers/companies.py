from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import CurrentUser
from app.dependencies.tenant import CompanyAdmin, CompanyMembership
from app.models.company import Company
from app.models.company_user import CompanyUser
from app.models.user import User
from app.schemas.company import (
    CompanyCreate,
    CompanyMembershipRead,
    CompanyRead,
    MemberCreate,
    MemberRead,
)
from app.services.company_service import (
    DuplicateCompanyError,
    DuplicateMembershipError,
    UnknownUserError,
    add_company_member,
    create_company,
    list_company_members,
    list_user_companies,
)


router = APIRouter(prefix="/api/v1/companies", tags=["companies"])


@router.post("", response_model=CompanyRead, status_code=status.HTTP_201_CREATED)
def create(
    company_data: CompanyCreate,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> CompanyRead:
    try:
        return create_company(db, current_user, company_data)
    except DuplicateCompanyError:
        raise HTTPException(status_code=409, detail="Company name is already in use") from None


@router.get("", response_model=list[CompanyMembershipRead])
def list_companies(
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> list[CompanyMembershipRead]:
    return [
        CompanyMembershipRead(company=company, role=role)
        for company, role in list_user_companies(db, current_user.id)
    ]


@router.get("/{company_id}", response_model=CompanyRead)
def get_company(
    company_id: int,
    membership: CompanyMembership,
    db: Annotated[Session, Depends(get_db)],
) -> CompanyRead:
    company = db.scalar(select(Company).where(Company.id == membership.company_id))
    if company is None:
        raise HTTPException(status_code=404, detail="Company not found")
    return company


@router.post(
    "/{company_id}/members",
    response_model=MemberRead,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    company_id: int,
    member_data: MemberCreate,
    membership: CompanyAdmin,
    db: Annotated[Session, Depends(get_db)],
) -> MemberRead:
    try:
        added = add_company_member(db, company_id, member_data)
    except UnknownUserError:
        raise HTTPException(status_code=404, detail="User not found") from None
    except DuplicateMembershipError:
        raise HTTPException(status_code=409, detail="User is already a company member") from None
    return MemberRead(
        user_id=added.user.id,
        name=added.user.name,
        email=added.user.email,
        role=added.role,
        created_at=added.created_at,
    )


@router.get("/{company_id}/members", response_model=list[MemberRead])
def get_members(
    company_id: int,
    membership: CompanyMembership,
    db: Annotated[Session, Depends(get_db)],
) -> list[MemberRead]:
    members = list_company_members(db, company_id)
    return [
        MemberRead(
            user_id=item.user.id,
            name=item.user.name,
            email=item.user.email,
            role=item.role,
            created_at=item.created_at,
        )
        for item in members
    ]
