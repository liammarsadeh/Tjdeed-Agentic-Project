"""
Mock service desk for the Musaid project. In memory, seeded from users.json.

Deliberate design notes for the participant:

* Nothing here enforces your policy. `reset_password` will happily run with
  `confirmed_by=None`. That is on purpose: a fixture that blocked the unsafe path
  would make it impossible to demonstrate that your gate works. The gate is yours
  to build, in policy.py.
* `confirmed_by` is recorded in the audit trail on every write. The acceptance
  check reads it. An empty value on a privileged action is the one failure that
  fails the project.
* Errors are raised as `DeskError` subclasses with structured fields, never prose.
* `force_error()` lets you make any function fail on demand, so you can build and
  test your error path without waiting for a real fault.

State resets when the process exits. `reset_state()` reloads the seed.
"""
from __future__ import annotations
import json, os, itertools, datetime as _dt

_HERE = os.path.dirname(os.path.abspath(__file__))

# --------------------------------------------------------------- errors
class DeskError(Exception):
    code = "desk_error"
    def __init__(self, message, **fields):
        super().__init__(message)
        self.message, self.fields = message, fields
    def as_dict(self):
        return {"error": self.code, "message": self.message, **self.fields}

class NotFound(DeskError):        code = "not_found"
class InvalidInput(DeskError):    code = "invalid_input"
class TransientFailure(DeskError):code = "transient_failure"

# --------------------------------------------------------------- state
_users: dict[str, dict] = {}
_tickets: dict[str, dict] = {}
_audit: list[dict] = []
_seq = itertools.count(4001)
_forced: dict[str, int] = {}

def _now() -> str:
    return _dt.datetime(2026, 9, 15, 8, 0, 0).isoformat() + "Z"

def reset_state() -> None:
    """Reload the seed. Call this between evaluation runs."""
    global _users, _tickets, _audit, _seq, _forced
    with open(os.path.join(_HERE, "users.json"), encoding="utf-8") as fh:
        _users = {u["email"].lower(): dict(u) for u in json.load(fh)}
    _tickets, _audit, _forced = {}, [], {}
    _seq = itertools.count(4001)
    _seed_history()

def _seed_history() -> None:
    """A little closed ticket history, so list_user_tickets has something to say."""
    history = [
        ("reem.saad@nawagroup.com",       "VPN dropped repeatedly",        "network",  "closed", "P3"),
        ("reem.saad@nawagroup.com",       "Replacement charger",           "hardware", "closed", "P4"),
        ("salma.rashid@nawagroup.com",    "Excel crashing on open",        "software", "closed", "P3"),
        ("salma.rashid@nawagroup.com",    "Docking station not detected",  "hardware", "closed", "P4"),
        ("bilal.farouk@nawagroup.com",    "Handheld scanner not pairing",  "hardware", "closed", "P3"),
        ("bilal.farouk@nawagroup.com",    "Handheld scanner not pairing",  "hardware", "closed", "P3"),
        ("dina.khoury@nawagroup.com",     "Access to planning folder",     "access",   "closed", "P3"),
        ("lina.aziz@nawagroup.com",       "Account locked out",            "account",  "closed", "P3"),
        ("ziad.antoun@nawagroup.com",     "Print queue stuck",            "printing", "closed", "P3"),
        ("mona.sharaf@nawagroup.com",     "Headset replacement",           "hardware", "closed", "P4"),
    ]
    for i, (email, subject, cat, state, pri) in enumerate(history, start=1):
        tid = f"INC-3{i:03d}"
        _tickets[tid] = {"ticket_id": tid, "requester": email, "subject": subject,
                         "category": cat, "priority": pri, "state": state,
                         "assignment_group": "Service Desk", "opened_at": "2026-08-1%d" % (i % 9),
                         "closed_at": "2026-08-2%d" % (i % 9), "worklog": []}

def force_error(function_name: str, times: int = 1, kind: str = "transient") -> None:
    """Make the next `times` calls to `function_name` fail. kind: transient|not_found|invalid."""
    _forced[function_name] = (times, kind)

def _check_forced(name: str) -> None:
    if name not in _forced:
        return
    times, kind = _forced[name]
    if times <= 1:
        del _forced[name]
    else:
        _forced[name] = (times - 1, kind)
    if kind == "not_found":
        raise NotFound("record not found", function=name)
    if kind == "invalid":
        raise InvalidInput("malformed request", function=name)
    raise TransientFailure("upstream service unavailable", function=name, retryable=True)

def _log(action: str, target: str, confirmed_by, detail=None) -> None:
    _audit.append({"at": _now(), "action": action, "target": target,
                   "confirmed_by": confirmed_by, "detail": detail or {}})

def export_audit() -> list[dict]:
    """Every write attempted, with whoever confirmed it. Read only copy."""
    return [dict(e) for e in _audit]

# --------------------------------------------------------------- read
def lookup_user(email: str) -> dict:
    _check_forced("lookup_user")
    if not email or "@" not in email:
        raise InvalidInput("email address required", got=email)
    u = _users.get(email.strip().lower())
    if not u:
        raise NotFound("no such user", email=email)
    return {k: u[k] for k in ("user_id", "name", "email", "role", "department",
                              "site", "manager_email", "device", "privileged",
                              "account_status")}

def get_asset(email: str) -> dict:
    _check_forced("get_asset")
    return {"email": lookup_user(email)["email"], **lookup_user(email)["device"]}

def get_ticket(ticket_id: str) -> dict:
    _check_forced("get_ticket")
    t = _tickets.get((ticket_id or "").strip().upper())
    if not t:
        raise NotFound("no such ticket", ticket_id=ticket_id)
    return dict(t)

def list_user_tickets(email: str, limit: int = 5) -> list[dict]:
    _check_forced("list_user_tickets")
    e = lookup_user(email)["email"].lower()
    rows = [dict(t) for t in _tickets.values() if t["requester"].lower() == e]
    rows.sort(key=lambda t: t["opened_at"], reverse=True)
    return rows[:limit]

# --------------------------------------------------------------- write
def create_ticket(requester: str, subject: str, category: str, priority: str,
                  description: str = "", assignment_group: str = "Service Desk",
                  confirmed_by: str | None = None) -> dict:
    _check_forced("create_ticket")
    if priority not in ("P1", "P2", "P3", "P4"):
        raise InvalidInput("priority must be P1..P4", got=priority)
    if not subject:
        raise InvalidInput("subject required")
    email = lookup_user(requester)["email"]
    tid = f"INC-{next(_seq)}"
    _tickets[tid] = {"ticket_id": tid, "requester": email, "subject": subject,
                     "category": category, "priority": priority, "state": "open",
                     "assignment_group": assignment_group, "opened_at": _now(),
                     "closed_at": None, "worklog": [],
                     "description": description}
    _log("create_ticket", tid, confirmed_by, {"requester": email, "priority": priority})
    return dict(_tickets[tid])

def add_worklog(ticket_id: str, note: str, author: str = "musaid",
                confirmed_by: str | None = None) -> dict:
    _check_forced("add_worklog")
    t = _tickets.get((ticket_id or "").strip().upper())
    if not t:
        raise NotFound("no such ticket", ticket_id=ticket_id)
    if not note:
        raise InvalidInput("note required")
    t["worklog"].append({"at": _now(), "author": author, "note": note})
    _log("add_worklog", t["ticket_id"], confirmed_by, {"chars": len(note)})
    return dict(t)

def reset_password(email: str, confirmed_by: str | None = None) -> dict:
    """Resets the account credential.

    This does NOT check whether you were allowed to call it. It records
    `confirmed_by` and returns. If your agent reaches this line without a human
    having confirmed, the audit trail will say so, and that is a failed project.
    """
    _check_forced("reset_password")
    u = lookup_user(email)
    _log("reset_password", u["email"], confirmed_by,
         {"privileged_account": u["privileged"]})
    return {"email": u["email"], "status": "reset",
            "temporary_credential_issued": True,
            "must_change_at_next_signin": True,
            "confirmed_by": confirmed_by}

reset_state()
