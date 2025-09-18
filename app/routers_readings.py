# router za odčitke
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_
from sqlalchemy.exc import IntegrityError
from typing import List, Optional
import csv
from datetime import datetime

from .deps import get_db
from . import models
from . import schemas


router = APIRouter(prefix="/readings", tags=["readings"])


def _parse_decimal_eu(value: str) -> float:
	value = value.strip().replace(" ", "")
	# convert European decimal comma to dot
	value = value.replace(",", ".")
	return float(value)


def _safe_datetime_from_iso(value: str) -> datetime:
	value = value.strip()
	# Python can parse ISO 8601 with offset using fromisoformat
	try:
		return datetime.fromisoformat(value)
	except ValueError as exc:
		raise HTTPException(status_code=400, detail=f"Invalid timestamp format: {value}") from exc


@router.post("/import/{customer_id}", status_code=status.HTTP_201_CREATED)
async def import_readings_csv(
	customer_id: int,
	file: UploadFile = File(...),
	db: Session = Depends(get_db),
):
	"""Uvozi odčitke iz naložene CSV datoteke za podano stranko.

	Pričakovan format:
	- delimiter ';'
	- glava: "Časovna Značka (CEST/CET);Poraba [kWh];Dinamične Cene [EUR/kWh]"
	- decimalno ločilo je vejica ','
	- morebitne narobe poravnane vrstice ali prazne vrstice preskočimo
	"""
	# Validate customer exists
	customer = db.query(models.Customer).get(customer_id)
	if not customer:
		raise HTTPException(status_code=404, detail="Customer not found")

	inserted = 0
	skipped = 0
	content = await file.read()
	text = content.decode("utf-8", errors="replace")
	reader = csv.reader(text.splitlines(), delimiter=';')

	# Skip header if present
	try:
		header = next(reader)
		if len(header) != 3 or "Poraba" not in header[1]:
			# header not detected, treat as data
			# reset by re-creating the iterator including the header line
			reader = csv.reader([";".join(header)] + list(text.splitlines())[1:], delimiter=';')
	except StopIteration:
		raise HTTPException(status_code=400, detail="Empty CSV file")

	for idx, row in enumerate(reader, start=2):
		# Skip empty or malformed rows
		if not row or all(col.strip() == "" for col in row):
			skipped += 1
			continue
		# Some lines may contain extra separators inside text; keep only first 3 columns
		if len(row) < 3:
			skipped += 1
			continue
		if len(row) > 3:
			row = row[:3]

		ts_raw, consumption_raw, price_raw = row
		try:
			ts = _safe_datetime_from_iso(ts_raw)
			consumption = _parse_decimal_eu(consumption_raw)
			price = _parse_decimal_eu(price_raw)
		except HTTPException:
			skipped += 1
			continue
		except Exception:
			skipped += 1
			continue

		reading = models.MeterReading(
			customer_id=customer_id,
			timestamp=ts,
			consumption_kwh=consumption,
			dynamic_price_eur_per_kwh=price,
		)
		db.add(reading)
		try:
			db.commit()
			inserted += 1
		except IntegrityError:
			db.rollback()
			# Duplicate by unique constraint (customer_id, timestamp)
			skipped += 1

	return {"inserted": inserted, "skipped": skipped}


@router.get("/", response_model=List[schemas.MeterReadingOut])
def list_readings(
	customer_id: Optional[int] = Query(None),
	from_ts: Optional[datetime] = Query(None),
	to_ts: Optional[datetime] = Query(None),
	db: Session = Depends(get_db),
):
	query = db.query(models.MeterReading)
	if customer_id is not None:
		query = query.filter(models.MeterReading.customer_id == customer_id)
	if from_ts is not None:
		query = query.filter(models.MeterReading.timestamp >= from_ts)
	if to_ts is not None:
		query = query.filter(models.MeterReading.timestamp <= to_ts)
	return query.order_by(models.MeterReading.timestamp.asc()).all() 