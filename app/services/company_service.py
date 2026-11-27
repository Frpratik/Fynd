from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.company import Company
from app.models.company_user import CompanyUser
from app.models.user import User
from app.schemas.company import CompanyCreate, MemberCreate


class DuplicateCompanyError(Exception):
    pass


class DuplicateMembershipError(Exception):
    pass

class UnknownUserError(Exception):
    pass


def create_company(db: Session, owner: User, company_data: CompanyCreate) -> Company:
    company = Company(name=company_data.name.strip())
    db.add(company)
    try:
        db.flush()
        db.add(CompanyUser(user_id=owner.id, company_id=company.id, role="admin"))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateCompanyError from exc
    db.refresh(company)
    return company


def list_user_companies(db: Session, user_id: int) -> list[tuple[Company, str]]:
    rows = db.execute(
        select(Company, CompanyUser.role)
        .join(CompanyUser, CompanyUser.company_id == Company.id)
        .where(CompanyUser.user_id == user_id)
        .order_by(Company.name)
    )
    return [(row[0], row[1]) for row in rows]


def add_company_member(
    db: Session, company_id: int, member_data: MemberCreate
) -> CompanyUser:
    user = db.scalar(select(User).where(User.email == str(member_data.email).lower()))
    if user is None:
        raise UnknownUserError
    membership = CompanyUser(
        user_id=user.id, company_id=company_id, role=member_data.role.value
    )
    db.add(membership)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateMembershipError from exc
    db.refresh(membership)
    return membership


def list_company_members(db: Session, company_id: int) -> list[CompanyUser]:
    return list(
        db.scalars(
            select(CompanyUser)
            .where(CompanyUser.company_id == company_id)
            .order_by(CompanyUser.created_at, CompanyUser.id)
        )
    )
