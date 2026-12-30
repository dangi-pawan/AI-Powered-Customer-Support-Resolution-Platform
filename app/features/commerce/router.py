from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.features.commerce.schemas import CartItemAdd, CartItemUpdate, CartRead, OrderRead
from app.features.commerce.service import (
    CommerceConflictError,
    CommerceNotFoundError,
    add_cart_item,
    checkout,
    get_cart,
    get_order,
    list_orders,
    remove_cart_item,
    update_cart_item,
)
from app.features.customers.dependencies import CurrentCustomer, DbSession

router = APIRouter(prefix="/api/v1", tags=["Commerce"])


def _not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Resource not found",
    )


def _conflict(exc: CommerceConflictError) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=str(exc),
    )


@router.get("/cart", response_model=CartRead)
async def read_cart(session: DbSession, customer: CurrentCustomer) -> CartRead:
    try:
        return await get_cart(session, customer.id)
    except CommerceConflictError as exc:
        raise _conflict(exc) from exc


@router.post("/cart/items", response_model=CartRead)
async def add_item(
    data: CartItemAdd,
    session: DbSession,
    customer: CurrentCustomer,
) -> CartRead:
    try:
        return await add_cart_item(
            session,
            customer.id,
            data.product_id,
            data.quantity,
        )
    except CommerceNotFoundError:
        raise _not_found() from None
    except CommerceConflictError as exc:
        raise _conflict(exc) from exc


@router.patch("/cart/items/{product_id}", response_model=CartRead)
async def edit_item(
    product_id: UUID,
    data: CartItemUpdate,
    session: DbSession,
    customer: CurrentCustomer,
) -> CartRead:
    try:
        return await update_cart_item(
            session,
            customer.id,
            product_id,
            data.quantity,
        )
    except CommerceNotFoundError:
        raise _not_found() from None


@router.delete("/cart/items/{product_id}", response_model=CartRead)
async def delete_item(
    product_id: UUID,
    session: DbSession,
    customer: CurrentCustomer,
) -> CartRead:
    try:
        return await remove_cart_item(session, customer.id, product_id)
    except CommerceNotFoundError:
        raise _not_found() from None


@router.post(
    "/orders/checkout",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED,
)
async def place_order(session: DbSession, customer: CurrentCustomer) -> OrderRead:
    try:
        order = await checkout(session, customer.id)
        return OrderRead.model_validate(order)
    except CommerceConflictError as exc:
        raise _conflict(exc) from exc


@router.get("/orders", response_model=list[OrderRead])
async def read_orders(session: DbSession, customer: CurrentCustomer) -> list[OrderRead]:
    orders = await list_orders(session, customer.id)
    return [OrderRead.model_validate(order) for order in orders]


@router.get("/orders/{order_id}", response_model=OrderRead)
async def read_order(
    order_id: UUID,
    session: DbSession,
    customer: CurrentCustomer,
) -> OrderRead:
    try:
        order = await get_order(session, customer.id, order_id)
        return OrderRead.model_validate(order)
    except CommerceNotFoundError:
        raise _not_found() from None
