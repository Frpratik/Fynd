from typing import Annotated

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies.auth import CurrentUser
from app.database.connection import get_db
from app.models.company_user import CompanyUser


def get_company_membership(
    company_id: int,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> CompanyUser:
    membership = db.scalar(
        select(CompanyUser).where(
            CompanyUser.company_id == company_id,
            CompanyUser.user_id == current_user.id,
        )
    )
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this company",
        )
    return membership


CompanyMembership = Annotated[CompanyUser, Depends(get_company_membership)]


def require_company_admin(membership: CompanyMembership) -> CompanyUser:
    if membership.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Company administrator role required",
        )
    return membership


CompanyAdmin = Annotated[CompanyUser, Depends(require_company_admin)]
