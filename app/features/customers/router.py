from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.config import settings
from app.core.security import create_access_token
from app.features.customers.dependencies import CurrentCustomer, DbSession
from app.features.customers.schemas import (
    CustomerRegistration,
    LoginRequest,
    TokenResponse,
    UserRead,
)
from app.features.customers.service import (
    EmailAlreadyRegisteredError,
    InactiveAccountError,
    InvalidCredentialsError,
    authenticate_customer,
    register_customer,
)

router = APIRouter(prefix="/api/v1", tags=["Customer Accounts"])


@router.post(
    "/auth/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
async def register(data: CustomerRegistration, session: DbSession) -> UserRead:
    try:
        user = await register_customer(session, data)
    except EmailAlreadyRegisteredError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from None
    return UserRead.model_validate(user)


@router.post("/auth/login", response_model=TokenResponse)
async def login(data: LoginRequest, session: DbSession) -> TokenResponse:
    try:
        user = await authenticate_customer(
            session, str(data.email), data.password.get_secret_value()
        )
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    except InactiveAccountError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is inactive",
        ) from None

    return TokenResponse(
        access_token=create_access_token(user.id),
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/auth/token", response_model=TokenResponse, include_in_schema=False)
async def oauth_login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: DbSession,
) -> TokenResponse:
    try:
        user = await authenticate_customer(session, form_data.username, form_data.password)
    except (InvalidCredentialsError, InactiveAccountError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    return TokenResponse(
        access_token=create_access_token(user.id),
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.get("/customers/me", response_model=UserRead)
async def read_current_customer(customer: CurrentCustomer) -> UserRead:
    return UserRead.model_validate(customer)
