"""Streamlit front end for the ticket tracker (talks to the FastAPI backend)."""
import os
from datetime import datetime

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

STATUSES = ["open", "in_progress", "done"]
PRIORITIES = ["low", "medium", "high"]
TIMEOUT = 5  # seconds


def api(method: str, path: str, **kwargs) -> requests.Response:
    """Call the backend. Shows a friendly error and stops if it is unreachable."""
    try:
        return requests.request(method, f"{API_URL}{path}", timeout=TIMEOUT, **kwargs)
    except requests.RequestException:
        st.error(f"Cannot reach the API at {API_URL}. Is uvicorn running?")
        st.stop()


def fmt_time(iso: str) -> str:
    """Turn '2026-12-18T12:23:34+00:00' into '18 Dec 2026, 12:23 UTC'."""
    return datetime.fromisoformat(iso).strftime("%d %b %Y, %H:%M UTC")


def show_api_error(response: requests.Response) -> None:
    """Display the backend's error message (422/404/...)."""
    try:
        detail = response.json().get("detail", response.text)
    except ValueError:
        detail = response.text
    if isinstance(detail, list):  # Pydantic validation errors
        detail = "; ".join(err.get("msg", "invalid input") for err in detail)
    st.error(f"Error {response.status_code}: {detail}")


st.set_page_config(page_title="Ticket Tracker", page_icon="🎫", layout="wide")
st.title("🎫 Mini Ticket Tracker")

# ---- Create ---------------------------------------------------------------
with st.form("create_ticket", clear_on_submit=True):
    st.subheader("New ticket")
    title = st.text_input("Title")
    description = st.text_area("Description")
    priority = st.selectbox("Priority", PRIORITIES, index=1)
    if st.form_submit_button("Create ticket"):
        resp = api(
            "POST",
            "/tickets",
            json={"title": title, "description": description, "priority": priority},
        )
        if resp.status_code == 201:
            st.success(f"Created ticket #{resp.json()['id']}")
        else:
            show_api_error(resp)

# ---- Filters --------------------------------------------------------------
st.subheader("Tickets")
col_status, col_priority = st.columns(2)
status_filter = col_status.selectbox("Filter by status", ["all"] + STATUSES)
priority_filter = col_priority.selectbox("Filter by priority", ["all"] + PRIORITIES)

params = {}
if status_filter != "all":
    params["status"] = status_filter
if priority_filter != "all":
    params["priority"] = priority_filter

resp = api("GET", "/tickets", params=params)
tickets = resp.json() if resp.ok else []

# ---- List + update status -------------------------------------------------
if not tickets:
    st.info("No tickets found.")

for ticket in tickets:
    with st.container(border=True):
        info, controls = st.columns([3, 2])
        info.markdown(f"**#{ticket['id']} · {ticket['title']}**")
        if ticket["description"]:
            info.write(ticket["description"])
        info.caption(
            f"Priority: {ticket['priority']} · Created: {fmt_time(ticket['created_at'])}"
        )

        new_status = controls.selectbox(
            "Status",
            STATUSES,
            index=STATUSES.index(ticket["status"]),
            key=f"status_{ticket['id']}",
        )
        save, remove = controls.columns(2)
        if save.button("Update status", key=f"save_{ticket['id']}"):
            result = api(
                "PATCH", f"/tickets/{ticket['id']}", json={"status": new_status}
            )
            if result.ok:
                st.rerun()
            else:
                show_api_error(result)
        if remove.button("Delete", key=f"del_{ticket['id']}"):
            result = api("DELETE", f"/tickets/{ticket['id']}")
            if result.status_code == 204:
                st.rerun()
            else:
                show_api_error(result)
