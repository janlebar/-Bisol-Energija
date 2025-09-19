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

## Running the Application

```bash
uvicorn main:app --reload
```
