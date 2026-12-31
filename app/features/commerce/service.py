from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.features.commerce.models import Cart, CartItem, Order, OrderItem
from app.features.commerce.schemas import CartLine, CartRead
from app.features.products.models import Product


class CommerceNotFoundError(Exception):
    pass


class CommerceConflictError(Exception):
    pass


async def _cart(
    session: AsyncSession,
    customer_id: UUID,
    *,
    lock: bool = False,
) -> Cart:
    query = (
        select(Cart)
        .options(selectinload(Cart.items).joinedload(CartItem.product))
        .where(Cart.customer_id == customer_id)
    )
    if lock:
        query = query.with_for_update()
    result = await session.execute(query)
    cart = result.scalar_one_or_none()
    if cart is None:
        cart = Cart(customer_id=customer_id, items=[])
        session.add(cart)
        try:
            await session.flush()
        except IntegrityError:
            await session.rollback()
            result = await session.execute(
                select(Cart)
                .options(selectinload(Cart.items).joinedload(CartItem.product))
                .where(Cart.customer_id == customer_id)
                .with_for_update()
            )
            cart = result.scalar_one()
    return cart


async def _read_cart(session: AsyncSession, customer_id: UUID) -> CartRead:
    statement = (
        select(Cart)
        .options(selectinload(Cart.items).joinedload(CartItem.product))
        .where(Cart.customer_id == customer_id)
        .execution_options(populate_existing=True)
    )
    result = await session.execute(statement)
    cart = result.scalar_one()
    lines = [
        CartLine(
            product_id=item.product.id,
            sku=item.product.sku,
            name=item.product.name,
            unit_price=item.product.unit_price,
            currency=item.product.currency,
            quantity=item.quantity,
            line_total=item.product.unit_price * item.quantity,
        )
        for item in cart.items
        if item.product.is_active
    ]
    currencies = {line.currency for line in lines}
    if len(currencies) > 1:
        raise CommerceConflictError("Cart items must use the same currency")
    subtotal = sum((line.line_total for line in lines), Decimal("0.00"))
    return CartRead(
        items=lines,
        subtotal=subtotal,
        currency=next(iter(currencies), None),
    )


async def get_cart(session: AsyncSession, customer_id: UUID) -> CartRead:
    await _cart(session, customer_id)
    return await _read_cart(session, customer_id)


async def add_cart_item(
    session: AsyncSession,
    customer_id: UUID,
    product_id: UUID,
    quantity: int,
) -> CartRead:
    product = await session.get(Product, product_id)
    if product is None or not product.is_active:
        raise CommerceNotFoundError
    try:
        cart = await _cart(session, customer_id, lock=True)
        currencies = {
            item.product.currency
            for item in cart.items
            if item.product.is_active
        }
        if currencies and product.currency not in currencies:
            raise CommerceConflictError("Cart items must use the same currency")
        existing = next(
            (item for item in cart.items if item.product_id == product_id),
            None,
        )
        if existing:
            if existing.quantity + quantity > 99:
                raise CommerceConflictError("Maximum quantity per product is 99")
            existing.quantity += quantity
        else:
            cart.items.append(
                CartItem(
                    product_id=product_id,
                    quantity=quantity,
                    product=product,
                )
            )
        await session.commit()
    except CommerceConflictError:
        await session.rollback()
        raise
    except IntegrityError as exc:
        await session.rollback()
        raise CommerceConflictError("Cart was changed concurrently; retry the request") from exc
    return await _read_cart(session, customer_id)


async def update_cart_item(
    session: AsyncSession,
    customer_id: UUID,
    product_id: UUID,
    quantity: int,
) -> CartRead:
    cart = await _cart(session, customer_id, lock=True)
    item = next(
        (item for item in cart.items if item.product_id == product_id),
        None,
    )
    if item is None:
        raise CommerceNotFoundError
    item.quantity = quantity
    await session.commit()
    return await _read_cart(session, customer_id)


async def remove_cart_item(
    session: AsyncSession,
    customer_id: UUID,
    product_id: UUID,
) -> CartRead:
    cart = await _cart(session, customer_id, lock=True)
    item = next(
        (item for item in cart.items if item.product_id == product_id),
        None,
    )
    if item is None:
        raise CommerceNotFoundError
    await session.delete(item)
    await session.commit()
    return await _read_cart(session, customer_id)


async def checkout(session: AsyncSession, customer_id: UUID) -> Order:
    cart = await _cart(session, customer_id, lock=True)
    items = [item for item in cart.items if item.product.is_active]
    if not items:
        raise CommerceConflictError("Cart is empty or contains no active products")
    currencies = {item.product.currency for item in items}
    if len(currencies) != 1:
        raise CommerceConflictError("Cart items must use the same currency")
    currency = currencies.pop()
    subtotal = sum(
        (item.product.unit_price * item.quantity for item in items),
        Decimal("0.00"),
    )
    order = Order(
        order_number=f"ORD-{uuid4().hex[:16].upper()}",
        customer_id=customer_id,
        status="placed",
        currency=currency,
        subtotal=subtotal,
        total_amount=subtotal,
        items=[
            OrderItem(
                product_id=item.product.id,
                product_sku=item.product.sku,
                product_name=item.product.name,
                unit_price=item.product.unit_price,
                quantity=item.quantity,
                line_total=item.product.unit_price * item.quantity,
            )
            for item in items
        ],
    )
    session.add(order)
    for item in list(cart.items):
        await session.delete(item)
    await session.commit()
    await session.refresh(order)
    return order


async def list_orders(session: AsyncSession, customer_id: UUID) -> list[Order]:
    statement = (
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.customer_id == customer_id)
        .order_by(Order.created_at.desc())
    )
    result = await session.execute(statement)
    return list(result.scalars().all())


async def get_order(
    session: AsyncSession,
    customer_id: UUID,
    order_id: UUID,
) -> Order:
    statement = (
        select(Order)
        .options(selectinload(Order.items))
        .where(
            Order.id == order_id,
            Order.customer_id == customer_id,
        )
    )
    result = await session.execute(statement)
    order = result.scalar_one_or_none()
    if order is None:
        raise CommerceNotFoundError
    return order
