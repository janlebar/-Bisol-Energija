from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

# classi za tabele v bazi za stranke
class Customer(Base):
	__tablename__ = "customers"

	id = Column(Integer, primary_key=True, index=True)
	name = Column(String, nullable=False)
	address = Column(String, nullable=False)
	tax_id = Column(String, nullable=True)
	meter_id = Column(String, nullable=True, unique=True)

	readings = relationship("MeterReading", back_populates="customer", cascade="all, delete-orphan")
	invoices = relationship("Invoice", back_populates="customer", cascade="all, delete-orphan")

# classi za tabele v bazi za odčitke
class MeterReading(Base):
	__tablename__ = "meter_readings"
	__table_args__ = (
		UniqueConstraint("customer_id", "timestamp", name="uq_customer_timestamp"),
	)

	id = Column(Integer, primary_key=True, index=True)
	# foreign key to (relacija na tabelo customers, podrejena tabela)
	customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
	timestamp = Column(DateTime, nullable=False, index=True)
	consumption_kwh = Column(Float, nullable=False)
	dynamic_price_eur_per_kwh = Column(Float, nullable=False)

	customer = relationship("Customer", back_populates="readings")


# classi za tabele v bazi za račune
class Invoice(Base):
	__tablename__ = "invoices"

	id = Column(Integer, primary_key=True, index=True)
	# enako kot tabela za odčitke je podrejena tabeli za stranke
	customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
	period_start = Column(DateTime, nullable=False)
	period_end = Column(DateTime, nullable=False)
	subtotal_eur = Column(Float, nullable=False)
	tax_rate = Column(Float, nullable=False, default=0.22)
	tax_amount_eur = Column(Float, nullable=False)
	total_eur = Column(Float, nullable=False)
	created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
	pdf_path = Column(String, nullable=True)

	customer = relationship("Customer", back_populates="invoices") 