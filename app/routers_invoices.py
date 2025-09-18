# router za račune
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from datetime import datetime

from .deps import get_db
from . import models
from . import schemas


router = APIRouter(prefix="/invoices", tags=["invoices"])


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
	tax_amount = round(subtotal * tax_rate, 2)
	total = round(subtotal + tax_amount, 2)

	invoice = models.Invoice(
		customer_id=payload.customer_id,
		period_start=payload.period_start,
		period_end=payload.period_end,
		subtotal_eur=round(subtotal, 2),
		tax_rate=tax_rate,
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