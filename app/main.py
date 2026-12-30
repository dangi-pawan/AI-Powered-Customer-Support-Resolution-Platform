from fastapi import FastAPI

app = FastAPI(
    title="AI-Powered Customer Support Platform",
    description="Customer support and resolution API",
    version="0.1.0",
)


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    return {"status": "healthy"}
