from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import dispose_database, get_db
from app.features.commerce.router import router as commerce_router
from app.features.customers.router import router as customer_router
from app.features.products.router import router as product_router
from app.features.support.router import router as support_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    try:
        yield
    finally:
        await dispose_database()


app = FastAPI(
    title=settings.APP_NAME,
    description="Customer support and resolution API",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(customer_router)
app.include_router(product_router)
app.include_router(commerce_router)
app.include_router(support_router)


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Liveness probe: confirms that the API process is running."""
    return {"status": "healthy"}


@app.get("/health/ready", tags=["Health"])
async def readiness_check(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    """Readiness probe: confirms that the application can reach PostgreSQL."""
    try:
        await session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable",
        ) from exc

    return {"status": "ready", "database": "connected"}
