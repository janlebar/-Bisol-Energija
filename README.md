# BISOL Energija Test App

A FastAPI application for BISOL Energija test.

## Installation

1. Activate the virtual environment:

   ```bash
   source venv/bin/activate
   ```

2. Install dependencies from pyproject.toml:

   ```bash
   pip install fastapi uvicorn sqlmodel sqlalchemy pydantic jinja2 pandas python-dateutil tzdata python-multipart weasyprint
   ```

   Or install specific versions as defined in pyproject.toml:

   ```bash
   pip install fastapi==0.116.2 uvicorn==0.35.0 sqlmodel==0.0.25 SQLAlchemy==2.0.43 pydantic==2.11.9 pydantic_core==2.33.2 Jinja2==3.1.6 pandas==2.3.2 python-dateutil==2.9.0.post0 tzdata==2025.2 python-multipart==0.0.20 weasyprint==66.0
   ```

## Running the Application

```bash
uvicorn main:app --reload
```

## Development

This project uses FastAPI with SQLModel for database operations and data validation.
