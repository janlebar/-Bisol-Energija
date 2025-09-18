# router za stranke
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from .deps import get_db
from . import models
from .schemas import CustomerCreate, CustomerUpdate, CustomerOut

router = APIRouter(prefix="/customers", tags=["customers"]) 

@router.post("/", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(payload: CustomerCreate, db: Session = Depends(get_db)):
	customer = models.Customer(**payload.model_dump())
	db.add(customer)
	db.commit()
	db.refresh(customer)
	return customer

@router.get("/", response_model=List[CustomerOut])
def list_customers(db: Session = Depends(get_db)):
	return db.query(models.Customer).order_by(models.Customer.id).all()

@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: int, db: Session = Depends(get_db)):
	customer = db.query(models.Customer).get(customer_id)
	if not customer:
		raise HTTPException(status_code=404, detail="Customer not found")
	return customer

@router.put("/{customer_id}", response_model=CustomerOut)
def update_customer(customer_id: int, payload: CustomerUpdate, db: Session = Depends(get_db)):
	customer = db.query(models.Customer).get(customer_id)
	if not customer:
		raise HTTPException(status_code=404, detail="Customer not found")
	for field, value in payload.model_dump(exclude_unset=True).items():
		setattr(customer, field, value)
	db.commit()
	db.refresh(customer)
	return customer

@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(customer_id: int, db: Session = Depends(get_db)):
	customer = db.query(models.Customer).get(customer_id)
	if not customer:
		raise HTTPException(status_code=404, detail="Customer not found")
	db.delete(customer)
	db.commit()
	return None 