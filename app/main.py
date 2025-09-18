from fastapi import FastAPI
from .database import Base, engine
from .routers_customers import router as customers_router

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Energy Invoice Api",
    description="Simple tool for invoices",
    version="1.0.0"
)

# Include API routes
app.include_router(customers_router)

@app.get("/")
def root():
    return {
        "message": "Energy Invoice API",
        "docs": "/docs",
        "endpoints": {
            "customers": "/customers"
        }
    } 