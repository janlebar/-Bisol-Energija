from fastapi import FastAPI
from .database import Base, engine
from .routers_customers import router as customers_router
from .routers_readings import router as readings_router
from .routers_invoices import router as invoices_router

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Energy Invoice Generator",
    description="Simple tool for generating invoices for delivered electrical energy",
    version="1.0.0"
)

# Include API routes
app.include_router(customers_router)
app.include_router(readings_router)
app.include_router(invoices_router)

@app.get("/")
def root():
    return {
        "message": "Energy Invoice Generator API",
        "docs": "/docs",
        "endpoints": {
            "customers": "/customers",
            "readings": "/readings",
            "invoices": "/invoices"
        }
    } 