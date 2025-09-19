from fastapi import FastAPI, Request, Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from .database import Base, engine
from .routers_customers import router as customers_router
from .routers_readings import router as readings_router
from .routers_invoices import router as invoices_router
from .deps import get_db
from . import models
import os

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Energy Invoice Generator",
    description="Simple tool for generating invoices for delivered electrical energy",
    version="1.0.0"
)

# Setup templates
templates = Jinja2Templates(directory="app/templates")

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Include API routes
app.include_router(customers_router)
app.include_router(readings_router)
app.include_router(invoices_router)

# Web routes
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("home.html", {"request": request})

@app.get("/customers", response_class=HTMLResponse)
async def customers_page(request: Request, db: Session = Depends(get_db)):
    customers = db.query(models.Customer).all()
    return templates.TemplateResponse("customers.html", {"request": request, "customers": customers})

@app.get("/import", response_class=HTMLResponse)
async def import_page(request: Request, db: Session = Depends(get_db)):
    customers = db.query(models.Customer).all()
    return templates.TemplateResponse("import.html", {"request": request, "customers": customers})

@app.get("/invoices", response_class=HTMLResponse)
async def invoices_page(request: Request, db: Session = Depends(get_db)):
    invoices = db.query(models.Invoice).order_by(models.Invoice.created_at.desc()).all()
    return templates.TemplateResponse("invoices.html", {"request": request, "invoices": invoices})

# Serve data files
@app.get("/data/{filename}")
async def serve_data_file(filename: str):
    file_path = f"data/{filename}"
    if os.path.exists(file_path):
        return FileResponse(file_path)
    else:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="File not found")

@app.get("/api")
def api_info():
    return {
        "message": "Energy Invoice Generator API",
        "docs": "/docs",
        "endpoints": {
            "customers": "/customers",
            "readings": "/readings",
            "invoices": "/invoices"
        }
    }
