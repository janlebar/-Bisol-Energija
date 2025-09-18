from typing import Generator
from sqlalchemy.orm import Session
from .database import SessionLocal


def get_db() -> Generator[Session, None, None]:
	"""ensure it is closed after the request."""
	db = SessionLocal()
	try:
		yield db
	finally:
		db.close() 