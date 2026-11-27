from fastapi import FastAPI

from app.routers import auth, companies, documents


app = FastAPI(title="Multi-Tenant Document Management API", version="1.0.0")
app.include_router(auth.router)
app.include_router(companies.router)
app.include_router(documents.router)


@app.get("/", tags=["health"])
def health_check() -> dict[str, str]:
    return {"message": "Multi-Tenant Document Management API is running"}
