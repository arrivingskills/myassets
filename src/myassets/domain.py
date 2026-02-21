"""
Pure domain objects — no SQLAlchemy, no database awareness.

These mirror the entities in models.py but are plain dataclasses that
your business logic can depend on without pulling in any infrastructure.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal


# ---------------------------------------------------------------------------
# Enums (duplicated so the domain layer has its own copy)
# ---------------------------------------------------------------------------


class DealStage(str, enum.Enum):
    LEAD = "lead"
    QUALIFIED = "qualified"
    PROPOSAL = "proposal"
    NEGOTIATION = "negotiation"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"


class ActivityType(str, enum.Enum):
    CALL = "call"
    EMAIL = "email"
    MEETING = "meeting"
    NOTE = "note"
    TASK = "task"


# ---------------------------------------------------------------------------
# Domain objects
# ---------------------------------------------------------------------------


@dataclass
class Contact:
    first_name: str
    last_name: str
    id: str | None = None
    email: str | None = None
    phone: str | None = None
    job_title: str | None = None
    company_id: str | None = None
    is_active: bool = True
    notes: str | None = None

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


@dataclass
class Company:
    name: str
    id: str | None = None
    industry: str | None = None
    website: str | None = None
    phone: str | None = None
    address: str | None = None
    notes: str | None = None
    contacts: list[Contact] = field(default_factory=list)


@dataclass
class Deal:
    title: str
    id: str | None = None
    description: str | None = None
    stage: DealStage = DealStage.LEAD
    value: Decimal | None = None
    currency: str = "GBP"
    expected_close_date: date | None = None
    company_id: str | None = None
    contact_id: str | None = None
    notes: str | None = None


@dataclass
class Activity:
    activity_type: ActivityType
    subject: str
    id: str | None = None
    description: str | None = None
    scheduled_at: datetime | None = None
    completed_at: datetime | None = None
    is_done: bool = False
    contact_id: str | None = None
    deal_id: str | None = None
