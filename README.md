# BISOL Energija Test App

A FastAPI application for BISOL Energija test.

## Development

1. Create venv

   ```bash
   python3 -m venv venv
   ```

2. Activate the virtual environment:

   ```bash
   source venv/bin/activate
   ```

3. Install dependencies from pyproject.toml:

   ```bash
   pip install .
   ```

## Running the Application

```bash
uvicorn main:app --reload
```p

## Docker Compose

- **Start (build and run)**:

  ```bash
  docker compose up -d
  ```

- **Verify API**:

  ```bash
  curl http://localhost:8000/api
  ```

  Open docs at `http://localhost:8000/docs`.

- **Stop**:

  ```bash
  docker compose down
  ```
