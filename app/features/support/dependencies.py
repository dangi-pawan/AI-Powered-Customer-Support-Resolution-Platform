from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.db.session import get_db
from app.features.customers.models import User

DbSession = Annotated[AsyncSession, Depends(get_db)]
bearer_scheme = HTTPBearer()


async def get_current_agent(
    session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
) -> User:
    try:
        user_id: UUID = decode_access_token(credentials.credentials)
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    result = await session.execute(
        select(User).where(
            User.id == user_id,
            User.account_type.in_({"agent", "admin"}),
            User.is_active.is_(True),
        )
    )
    agent = result.scalar_one_or_none()
    if agent is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Support agent access required",
        )
    return agent


CurrentAgent = Annotated[User, Depends(get_current_agent)]
