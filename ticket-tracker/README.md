# Mini Task/Ticket Tracker

A small full-stack app: **FastAPI** backend, **SQLite** storage, **Pydantic**
validation, a **Streamlit** UI and **pytest** tests.

Run the commands below from the project root (the directory containing
`requirements.txt`). After cloning the GitHub repository, enter its project
folder first:

```powershell
git clone https://github.com/thesaifullah/Ticket_Booking_System.git
Set-Location Ticket_Booking_System\ticket-tracker
```

For the submitted ZIP, extract it and run the commands from the extracted
directory; it already contains the project files at its root.

## Project layout

```
app/
  schemas.py   Pydantic models + validation rules
  db.py        SQLite functions (parameterized SQL)
  main.py      FastAPI routes
ui/
  streamlit_app.py   Streamlit front end
tests/
  test_tickets.py    pytest suite (uses tmp_path, never touches tickets.db)
```

## Install

```bash
python -m venv .venv
source .venv/bin/activate        # Windows Git Bash: source .venv/Scripts/activate
                                 # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env             # never commit .env or *.db
```

## Run the API

```bash
uvicorn app.main:app --reload
```

- Interactive docs: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

## Run the UI

In a **second terminal** (venv activated, API still running):

```bash
streamlit run ui/streamlit_app.py
```

In Windows PowerShell, if `streamlit` is not recognized, run it through the
project's virtual environment from the project root:

```powershell
.\.venv\Scripts\python.exe -m streamlit run .\ui\streamlit_app.py
```

Opens at http://localhost:8501. Create tickets, filter them, change a ticket's
status (`open` -> `in_progress` -> `done`) or delete it.

## Run the tests

```bash
pytest -v
```

## API summary

| Method | Path                  | Description                                   | Success | Errors   |
|--------|-----------------------|-----------------------------------------------|---------|----------|
| GET    | `/health`             | Returns `{"status": "ok"}`                    | 200     |          |
| POST   | `/tickets`            | Create a ticket                               | 201     | 422      |
| GET    | `/tickets`            | List tickets (`?status=` / `?priority=`)      | 200     | 422      |
| PATCH  | `/tickets/{id}`       | Update `status` and/or `priority`             | 200     | 404, 422 |
| DELETE | `/tickets/{id}`       | Delete a ticket                               | 204     | 404      |

Allowed values: `status` = `open | in_progress | done`,
`priority` = `low | medium | high`. Titles must not be empty.

## Design notes

- **DB path is passed into every `db.py` function.** The API gets it through a
  FastAPI dependency, so tests swap in a temporary database with
  `app.dependency_overrides` instead of patching globals.
- **404 vs 422:** 422 means the request body was malformed (Pydantic rejected
  it before our code ran); 404 means it was valid but the ticket ID doesn't exist.
- **SQL safety:** values always go through `?` placeholders.
