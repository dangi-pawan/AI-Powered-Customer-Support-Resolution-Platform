from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.features.customers.models import CustomerProfile, User
from app.features.customers.schemas import CustomerRegistration


class EmailAlreadyRegisteredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class InactiveAccountError(Exception):
    pass


async def register_customer(
    session: AsyncSession, data: CustomerRegistration
) -> User:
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
    await session.refresh(user)
    return user


async def authenticate_customer(
    session: AsyncSession, email: str, password: str
) -> User:
    result = await session.execute(
        select(User).where(User.email == email.strip().lower(), User.account_type == "customer")
    )
    user = result.scalar_one_or_none()
    if user is None or not verify_password(password, user.password_hash):
        raise InvalidCredentialsError
    if not user.is_active:
        raise InactiveAccountError
    user.last_login_at = datetime.now(UTC)
    await session.commit()
    return user
