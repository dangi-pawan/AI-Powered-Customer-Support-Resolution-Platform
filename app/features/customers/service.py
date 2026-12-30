from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.security import (
    create_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.features.customers.models import CustomerProfile, RefreshSession, User
from app.features.customers.schemas import CustomerRegistration


class EmailAlreadyRegisteredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class InactiveAccountError(Exception):
    pass


class InvalidRefreshTokenError(Exception):
    pass


class RefreshTokenReuseError(Exception):
    pass


async def load_customer(session: AsyncSession, user_id: UUID) -> User:
    result = await session.execute(
        select(User).options(selectinload(User.customer_profile)).where(User.id == user_id)
    )
    return result.scalar_one()


async def register_customer(session: AsyncSession, data: CustomerRegistration) -> User:
    normalized_email = str(data.email).strip().lower()
    user = User(
        email=normalized_email,
        password_hash=hash_password(data.password.get_secret_value()),
        account_type="customer",
    )
    user.customer_profile = CustomerProfile(
        first_name=data.first_name,
        last_name=data.last_name,
        phone=data.phone,
    )
    session.add(user)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise EmailAlreadyRegisteredError from exc
    return await load_customer(session, user.id)


async def authenticate_customer(session: AsyncSession, email: str, password: str) -> User:
    result = await session.execute(
        select(User)
        .options(selectinload(User.customer_profile))
        .where(User.email == email.strip().lower(), User.account_type == "customer")
    )
    user = result.scalar_one_or_none()
    if user is None or not verify_password(password, user.password_hash):
        raise InvalidCredentialsError
    if not user.is_active or user.customer_profile is None:
        raise InactiveAccountError
    user.last_login_at = datetime.now(UTC)
    await session.commit()
    return user


async def issue_refresh_session(
    session: AsyncSession, user_id: UUID
) -> tuple[str, RefreshSession]:
    raw_token = create_refresh_token()
    record = RefreshSession(
        user_id=user_id,
        family_id=uuid4(),
        token_hash=hash_refresh_token(raw_token),
        expires_at=datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    session.add(record)
    await session.commit()
    return raw_token, record


async def rotate_refresh_session(
    session: AsyncSession, raw_token: str
) -> tuple[User, str]:
    result = await session.execute(
        select(RefreshSession)
        .where(RefreshSession.token_hash == hash_refresh_token(raw_token))
        .with_for_update()
    )
    current = result.scalar_one_or_none()
    if current is None:
        raise InvalidRefreshTokenError

    now = datetime.now(UTC)
    if current.revoked_at is not None:
        await session.execute(
            update(RefreshSession)
            .where(RefreshSession.family_id == current.family_id)
            .values(revoked_at=now)
        )
        await session.commit()
        raise RefreshTokenReuseError
    if current.expires_at <= now:
        current.revoked_at = now
        await session.commit()
        raise InvalidRefreshTokenError

    user_result = await session.execute(
        select(User)
        .options(selectinload(User.customer_profile))
        .where(User.id == current.user_id, User.is_active.is_(True))
    )
    user = user_result.scalar_one_or_none()
    if user is None or user.customer_profile is None:
        current.revoked_at = now
        await session.commit()
        raise InvalidRefreshTokenError

    replacement_token = create_refresh_token()
    replacement = RefreshSession(
        user_id=user.id,
        family_id=current.family_id,
        token_hash=hash_refresh_token(replacement_token),
        expires_at=now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    session.add(replacement)
    await session.flush()
    current.revoked_at = now
    current.replaced_by_id = replacement.id
    await session.commit()
    return user, replacement_token


async def revoke_refresh_session(session: AsyncSession, raw_token: str) -> None:
    result = await session.execute(
        select(RefreshSession)
        .where(RefreshSession.token_hash == hash_refresh_token(raw_token))
        .with_for_update()
    )
    record = result.scalar_one_or_none()
    if record is not None and record.revoked_at is None:
        record.revoked_at = datetime.now(UTC)
        await session.commit()
