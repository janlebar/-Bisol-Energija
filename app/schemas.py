# schemas for the database basically types for the database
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