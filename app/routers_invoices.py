# router za račune
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, cast
from datetime import datetime
import os
from weasyprint import HTML, CSS
from weasyprint.text.fonts import FontConfiguration

from .deps import get_db
from . import models
from . import schemas


router = APIRouter(prefix="/invoices", tags=["invoices"])

templates = Jinja2Templates(directory="app/templates")

# Ensure PDFs directory exists
PDF_DIR = "app/static/pdfs"
os.makedirs(PDF_DIR, exist_ok=True)


def _compute_invoice_totals(db: Session, customer_id: int, period_start: datetime, period_end: datetime):
	# Vsota(poraba * cena) za interval [start, end]
	rows = (
		db.query(
			func.sum(models.MeterReading.consumption_kwh * models.MeterReading.dynamic_price_eur_per_kwh)
		)
		.filter(models.MeterReading.customer_id == customer_id)
		.filter(models.MeterReading.timestamp >= period_start)
		.filter(models.MeterReading.timestamp <= period_end)
		.one()
	)
	subtotal = rows[0] or 0.0
	return float(subtotal)


def _get_period_readings(db: Session, customer_id: int, period_start: datetime, period_end: datetime):
	return (
		db.query(models.MeterReading)
		.filter(models.MeterReading.customer_id == customer_id)
		.filter(models.MeterReading.timestamp >= period_start)
		.filter(models.MeterReading.timestamp <= period_end)
		.order_by(models.MeterReading.timestamp.asc())
		.all()
	)


@router.post("/", response_model=schemas.InvoiceOut, status_code=status.HTTP_201_CREATED)
def create_invoice(payload: schemas.InvoiceCreate, db: Session = Depends(get_db)):
	# Validate customer
	customer = db.query(models.Customer).get(payload.customer_id)
	if not customer:
		raise HTTPException(status_code=404, detail="Customer not found")
	if payload.period_end < payload.period_start:
		raise HTTPException(status_code=400, detail="period_end must be >= period_start")

	subtotal = _compute_invoice_totals(db, payload.customer_id, payload.period_start, payload.period_end)
	tax_rate = payload.tax_rate if payload.tax_rate is not None else 0.22
	tax_amount = round(float(subtotal) * float(tax_rate), 2)
	total = round(float(subtotal) + tax_amount, 2)

	invoice = models.Invoice(
		customer_id=payload.customer_id,
		period_start=payload.period_start,
		period_end=payload.period_end,
		subtotal_eur=round(float(subtotal), 2),
		tax_rate=float(tax_rate),
		tax_amount_eur=tax_amount,
		total_eur=total,
	)
	db.add(invoice)
	db.commit()
	db.refresh(invoice)
	return invoice


@router.get("/", response_model=List[schemas.InvoiceOut])
def list_invoices(db: Session = Depends(get_db)):
	return db.query(models.Invoice).order_by(models.Invoice.created_at.desc()).all()


@router.get("/{invoice_id}", response_model=schemas.InvoiceOut)
def get_invoice(invoice_id: int, db: Session = Depends(get_db)):
	invoice = db.query(models.Invoice).get(invoice_id)
	if not invoice:
		raise HTTPException(status_code=404, detail="Invoice not found")
	return invoice


@router.get("/{invoice_id}/html", response_class=HTMLResponse)
def render_invoice_html(request: Request, invoice_id: int, db: Session = Depends(get_db)):
	invoice = db.query(models.Invoice).get(invoice_id)
	if not invoice:
		raise HTTPException(status_code=404, detail="Invoice not found")
	customer = db.query(models.Customer).get(invoice.customer_id)
	if not customer:
		raise HTTPException(status_code=404, detail="Customer not found for invoice")

	readings = _get_period_readings(db, invoice.customer_id, invoice.period_start, invoice.period_end)
	energy_sum = sum(float(cast(float, r.consumption_kwh)) for r in readings)
	energy_kwh: float = round(energy_sum, 3)
	subtotal_eur: float = cast(float, invoice.subtotal_eur)
	avg_price: float = round((subtotal_eur / energy_kwh) if energy_kwh else 0.0, 5)

	# Podatki podjetja (primer)
	company = {
		"name": "Bisol Energija d.o.o.",
		"address": "Industrijska cesta 1, 1000 Ljubljana",
		"tax_id": "SI12345678",
		"iban": "SI56 1234 5678 9012 345",
		"bic": "BKSLSI2X",
		"email": "info@bisol-energija.si",
		"phone": "+386 1 234 56 78",
	}

	return templates.TemplateResponse(
		"invoice.html",
		{
			"request": request,
			"invoice": invoice,
			"customer": customer,
			"company": company,
			"readings": readings,
			"summary": {
				"energy_kwh": energy_kwh,
				"avg_price_eur_per_kwh": avg_price,
			},
		},
	)


@router.get("/{invoice_id}/pdf")
def generate_invoice_pdf(invoice_id: int, db: Session = Depends(get_db)):
	"""Generate PDF for invoice and save to static/pdfs/ directory."""
	invoice = db.query(models.Invoice).get(invoice_id)
	if not invoice:
		raise HTTPException(status_code=404, detail="Invoice not found")
	customer = db.query(models.Customer).get(invoice.customer_id)
	if not customer:
		raise HTTPException(status_code=404, detail="Customer not found for invoice")

	readings = _get_period_readings(db, invoice.customer_id, invoice.period_start, invoice.period_end)
	energy_sum = sum(float(cast(float, r.consumption_kwh)) for r in readings)
	energy_kwh: float = round(energy_sum, 3)
	subtotal_eur: float = cast(float, invoice.subtotal_eur)
	avg_price: float = round((subtotal_eur / energy_kwh) if energy_kwh else 0.0, 5)

	# Podatki podjetja (primer)
	company = {
		"name": "Bisol Energija d.o.o.",
		"address": "Industrijska cesta 1, 1000 Ljubljana",
		"tax_id": "SI12345678",
		"iban": "SI56 1234 5678 9012 345",
		"bic": "BKSLSI2X",
		"email": "info@bisol-energija.si",
		"phone": "+386 1 234 56 78",
	}

	# Generate HTML content
	html_content = templates.get_template("invoice.html").render(
		request=None,  # Not needed for PDF generation
		invoice=invoice,
		customer=customer,
		company=company,
		readings=readings,
		summary={
			"energy_kwh": energy_kwh,
			"avg_price_eur_per_kwh": avg_price,
		},
	)

	# Generate PDF filename
	pdf_filename = f"invoice_{invoice_id}_{invoice.created_at.strftime('%Y%m%d_%H%M%S')}.pdf"
	pdf_path = os.path.join(PDF_DIR, pdf_filename)

	# Convert HTML to PDF
	try:
		font_config = FontConfiguration()
		html_doc = HTML(string=html_content)
		css = CSS(string="""
			@page {
				size: A4;
				margin: 1cm;
			}
			body {
				font-family: Arial, sans-serif;
			}
			table {
				border-collapse: collapse;
				width: 100%;
			}
			th, td {
				border: 1px solid #ddd;
				padding: 8px;
				text-align: left;
			}
			th {
				background-color: #f2f2f2;
			}
		""", font_config=font_config)
		
		html_doc.write_pdf(pdf_path, stylesheets=[css], font_config=font_config)
		
		# Update invoice with PDF path
		invoice.pdf_path = pdf_path
		db.commit()
		
		return FileResponse(
			path=pdf_path,
			filename=pdf_filename,
			media_type="application/pdf"
		)
		
	except Exception as e:
		raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")
