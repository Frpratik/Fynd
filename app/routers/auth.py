from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.database.connection import get_db
from app.dependencies.auth import CurrentUser
from app.schemas.user import LoginRequest, TokenRead, UserCreate, UserRead
from app.services.auth_service import (
    DuplicateEmailError,
    InvalidCredentialsError,
    authenticate_user,
    register_user,
)


router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(
    user_data: UserCreate, db: Annotated[Session, Depends(get_db)]
) -> UserRead:
    try:
        return register_user(db, user_data)
    except DuplicateEmailError:
        raise HTTPException(status_code=409, detail="Email is already registered") from None


@router.post("/login", response_model=TokenRead)
def login(
    credentials: LoginRequest, db: Annotated[Session, Depends(get_db)]
) -> TokenRead:
    try:
        token = authenticate_user(db, str(credentials.email), credentials.password)
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    return TokenRead(access_token=token)


@router.get("/me", response_model=UserRead)
def read_current_user(current_user: CurrentUser) -> UserRead:
    return current_user
