# schemas for the database basically types for the database like zod for typescript
from typing import Optional
from pydantic import BaseModel
from datetime import datetime


class CustomerBase(BaseModel):
	name: str
	address: str
	tax_id: Optional[str] = None
	meter_id: Optional[str] = None


class CustomerCreate(CustomerBase):
	pass


class CustomerUpdate(BaseModel):
	name: Optional[str] = None
	address: Optional[str] = None
	tax_id: Optional[str] = None
	meter_id: Optional[str] = None


class CustomerOut(CustomerBase):
	id: int

	class Config:
		from_attributes = True


# Meter readings
class MeterReadingBase(BaseModel):
	timestamp: datetime
	consumption_kwh: float
	dynamic_price_eur_per_kwh: float


class MeterReadingCreate(MeterReadingBase):
	customer_id: int


class MeterReadingOut(MeterReadingBase):
	id: int
	customer_id: int

	class Config:
		from_attributes = True


# Invoices
class InvoiceBase(BaseModel):
	customer_id: int
	period_start: datetime
	period_end: datetime
	# optional override for tax
	tax_rate: Optional[float] = None


class InvoiceCreate(InvoiceBase):
	pass


class InvoiceOut(BaseModel):
	id: int
	customer_id: int
	period_start: datetime
	period_end: datetime
	subtotal_eur: float
	tax_rate: float
	tax_amount_eur: float
	total_eur: float
	created_at: datetime
	pdf_path: Optional[str] = None

	class Config:
		from_attributes = True 