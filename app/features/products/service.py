from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.products.models import Product
from app.features.products.schemas import ProductCreate, ProductUpdate


class DuplicateSKUError(Exception):
    pass


class ProductNotFoundError(Exception):
    pass


async def create_product(session: AsyncSession, data: ProductCreate) -> Product:
    product = Product(
        sku=data.sku.strip().upper(),
        name=data.name,
        description=data.description,
        unit_price=data.unit_price,
        currency=data.currency,
    )
    session.add(product)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise DuplicateSKUError from exc
    await session.refresh(product)
    return product


async def list_products(
    session: AsyncSession, *, offset: int = 0, limit: int = 20, search: str | None = None
) -> list[Product]:
    query = select(Product).where(Product.is_active.is_(True)).order_by(Product.name, Product.id)
    if search:
        query = query.where(Product.name.ilike(f"%{search}%") | Product.sku.ilike(f"%{search}%"))
    result = await session.execute(query.offset(offset).limit(limit))
    return list(result.scalars().all())


async def get_product(session: AsyncSession, product_id: UUID) -> Product:
    result = await session.execute(
        select(Product).where(Product.id == product_id, Product.is_active.is_(True))
    )
    product = result.scalar_one_or_none()
    if product is None:
        raise ProductNotFoundError
    return product


async def update_product(
    session: AsyncSession, product_id: UUID, data: ProductUpdate
) -> Product:
    result = await session.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if product is None:
        raise ProductNotFoundError
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(product, field, value)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise DuplicateSKUError from exc
    await session.refresh(product)
    return product
