from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.features.products.dependencies import CurrentAdmin, DbSession
from app.features.products.schemas import ProductCreate, ProductRead, ProductUpdate
from app.features.products.service import (
    DuplicateSKUError,
    ProductNotFoundError,
    create_product,
    get_product,
    list_products,
    update_product,
)

router = APIRouter(prefix="/api/v1/products", tags=["Products"])


@router.get("", response_model=list[ProductRead])
async def browse_products(
    session: DbSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
) -> list[ProductRead]:
    return [
        ProductRead.model_validate(product)
        for product in await list_products(session, offset=offset, limit=limit, search=search)
    ]


@router.get("/{product_id}", response_model=ProductRead)
async def read_product(product_id: UUID, session: DbSession) -> ProductRead:
    try:
        product = await get_product(session, product_id)
    except ProductNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        ) from None
    return ProductRead.model_validate(product)


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
async def add_product(
    data: ProductCreate, session: DbSession, _: CurrentAdmin
) -> ProductRead:
    try:
        product = await create_product(session, data)
    except DuplicateSKUError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="SKU already exists",
        ) from None
    return ProductRead.model_validate(product)


@router.patch("/{product_id}", response_model=ProductRead)
async def edit_product(
    product_id: UUID, data: ProductUpdate, session: DbSession, _: CurrentAdmin
) -> ProductRead:
    if not data.model_fields_set:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields to update",
        )
    try:
        product = await update_product(session, product_id, data)
    except ProductNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        ) from None
    except DuplicateSKUError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="SKU already exists",
        ) from None
    return ProductRead.model_validate(product)
