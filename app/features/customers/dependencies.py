from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import decode_access_token
from app.db.session import get_db
from app.features.customers.models import User

bearer_scheme = HTTPBearer()
DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_customer(
    session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        user_id: UUID = decode_access_token(credentials.credentials)
    except (jwt.InvalidTokenError, ValueError):
        raise credentials_error from None

    result = await session.execute(
        select(User)
        .options(selectinload(User.customer_profile))
        .where(User.id == user_id, User.account_type == "customer")
    )
    user = result.scalar_one_or_none()
    if user is None or not user.is_active or user.customer_profile is None:
        raise credentials_error
    return user


CurrentCustomer = Annotated[User, Depends(get_current_customer)]
