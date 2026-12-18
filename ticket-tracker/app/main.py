"""FastAPI application: HTTP routes for the ticket tracker."""
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Response, status

from app import db
from app.schemas import Priority, Status, Ticket, TicketCreate, TicketUpdate


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Make sure the tickets table exists when the server starts."""
    db.init_db(db.get_db_path())
    yield


app = FastAPI(title="Mini Ticket Tracker", lifespan=lifespan)


def db_path() -> str:
    """Dependency that supplies the DB path (tests override this)."""
    return db.get_db_path()


@app.get("/health")
def health() -> dict:
    """Liveness check."""
    return {"status": "ok"}


@app.post("/tickets", response_model=Ticket, status_code=status.HTTP_201_CREATED)
def create_ticket(payload: TicketCreate, path: str = Depends(db_path)) -> dict:
    """Create a ticket. Invalid input is rejected with 422 by Pydantic."""
    return db.create_ticket(
        path,
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
    )


@app.get("/tickets", response_model=list[Ticket])
def list_tickets(
    status: Optional[Status] = None,
    priority: Optional[Priority] = None,
    path: str = Depends(db_path),
) -> list[dict]:
    """List tickets, optionally filtered by ?status= and/or ?priority=."""
    return db.list_tickets(path, status=status, priority=priority)


@app.patch("/tickets/{ticket_id}", response_model=Ticket)
def update_ticket(
    ticket_id: int, payload: TicketUpdate, path: str = Depends(db_path)
) -> dict:
    """Update a ticket's status and/or priority. 404 if the ID is unknown."""
    ticket = db.update_ticket(
        path, ticket_id, status=payload.status, priority=payload.priority
    )
    if ticket is None:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found")
    return ticket


@app.delete("/tickets/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ticket(ticket_id: int, path: str = Depends(db_path)) -> Response:
    """Delete a ticket. 404 if the ID is unknown."""
    if not db.delete_ticket(path, ticket_id):
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
