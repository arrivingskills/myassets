# Domain / Service / Repository vs. "Fat Model" — Design Notes

## What this document covers

This project deliberately splits code into four layers rather than putting everything into ORM model classes. This document explains **why**, compares the two approaches side-by-side, and references concrete lines in the codebase.

---

## Layer map of the current codebase

| Layer | File | Depends on | Knows about SQLAlchemy? |
|---|---|---|---|
| **Domain** | `src/myassets/domain.py` | Nothing | ❌ |
| **Service** | `src/myassets/services.py` | `domain.py`, repository *Protocols* | ❌ |
| **Repository (interface)** | `src/myassets/repositories.py` (Protocols) | `domain.py` | ❌ |
| **Repository (impl)** | `src/myassets/repositories.py` (SqlAlchemy*) | `domain.py`, `models.py` | ✅ |
| **ORM / Infrastructure** | `src/myassets/models.py` | SQLAlchemy | ✅ |
| **Tests** | `tests/test_services.py` | `domain.py`, `services.py` | ❌ |

---

## The two approaches compared

### "Fat Model" approach (what we *don't* do)

In a typical Django / Rails-style "fat model", the ORM class **is** the domain object. Business logic lives as methods on the model, and services either don't exist or are thin wrappers. Everything depends on the database framework.

```python
# hypothetical fat-model style — NOT our code
class Deal(Base):                       # ORM class
    ...columns...

    def advance(self):                  # business rule buried inside ORM class
        ...

    def close_as_lost(self, reason):    # another business method
        ...

    def total_pipeline_value(cls, session):  # needs a session to query
        ...
```

### Domain / Service / Repository approach (what we *do*)

Business rules live on plain dataclasses in the domain layer. Services orchestrate use cases. Repositories abstract persistence. The ORM is just a mapping detail.

---

## Benefit 1 — The domain layer has zero dependencies

[domain.py](../src/myassets/domain.py) imports **only** the Python standard library:

```python
# domain.py L1-14
"""
Pure domain objects — no SQLAlchemy, no database awareness.
"""
import enum
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
```

The `Contact` dataclass ([domain.py, L46–L57](../src/myassets/domain.py#L46-L57)) is a plain object with a derived property:

```python
@dataclass
class Contact:
    first_name: str
    last_name: str
    ...
    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"
```

Compare this with the ORM `Contact` in [models.py, L138–L172](../src/myassets/models.py#L138-L172), which carries 30+ lines of `mapped_column` declarations, foreign keys, relationship definitions, and SQLAlchemy imports.

**Why this matters:**

- Domain objects are trivial to instantiate in tests — no engine, no session, no database.
- They can be serialised, passed across process boundaries, or used in a CLI / notebook without importing SQLAlchemy.
- Changes to the persistence layer (swap SQLite for Postgres, or drop SQLAlchemy for raw SQL) **never** touch the domain.

---

## Benefit 2 — Business rules are testable without a database

All business logic lives in the service layer. [services.py](../src/myassets/services.py) imports **only** domain objects and repository Protocols — never SQLAlchemy, never models:

```python
# services.py L1-12
"""
Business / service layer — depends ONLY on domain.py and the repository
Protocols.  Zero SQLAlchemy imports anywhere in this file.
"""
from myassets.domain import Company, Contact, Deal, DealStage
from myassets.repositories import CompanyRepository, DealRepository
```

The `DealService.advance_deal` method ([services.py, L53–L73](../src/myassets/services.py#L53-L73)) encodes a non-trivial business rule — the pipeline stage ordering and guard clauses:

```python
def advance_deal(self, deal_id: str) -> Deal:
    deal = self._repo.get(deal_id)
    order = [DealStage.LEAD, DealStage.QUALIFIED, DealStage.PROPOSAL,
             DealStage.NEGOTIATION, DealStage.CLOSED_WON]
    if deal.stage == DealStage.CLOSED_LOST:
        raise ValueError("Cannot advance a lost deal")
    ...
    deal.stage = order[idx + 1]
    return self._repo.save(deal)
```

In a fat-model approach this logic would sit inside the ORM class, meaning every test of `advance()` would need a live database session. In our approach, the **tests use trivial in-memory fakes** ([test_services.py, L24–L62](../tests/test_services.py#L24-L62)):

```python
class InMemoryCompanyRepository:
    def __init__(self) -> None:
        self._store: dict[str, Company] = {}

    def get(self, company_id: str) -> Company:
        return self._store[company_id]

    def save(self, company: Company) -> Company:
        if company.id is None:
            company.id = str(uuid4())
        self._store[company.id] = company
        return company
```

These fakes satisfy the Protocol without touching SQLAlchemy. Test execution is **instant** and requires no fixtures, migrations, or cleanup.

Concrete test examples:

| Test | What it proves | File & line |
|---|---|---|
| `test_advance_deal_from_lead_to_qualified` | Happy-path stage transition | [test_services.py, L130–L137](../tests/test_services.py#L130-L137) |
| `test_cannot_advance_lost_deal` | Guard clause works | [test_services.py, L148–L153](../tests/test_services.py#L148-L153) |
| `test_total_pipeline_value` | Aggregation excludes closed deals | [test_services.py, L168–L175](../tests/test_services.py#L168-L175) |
| `test_pipeline_value_ignores_none_values` | Handles missing values | [test_services.py, L177–L183](../tests/test_services.py#L177-L183) |

None of these tests import `models.py` or create a database.

---

## Benefit 3 — Repository Protocols decouple persistence from business logic

[repositories.py, L25–L40](../src/myassets/repositories.py#L25-L40) defines abstract contracts as `typing.Protocol` classes:

```python
class CompanyRepository(Protocol):
    def get(self, company_id: str) -> Company: ...
    def save(self, company: Company) -> Company: ...
    def list_all(self) -> list[Company]: ...

class DealRepository(Protocol):
    def get(self, deal_id: str) -> Deal: ...
    def save(self, deal: Deal) -> Deal: ...
    def find_by_stage(self, stage: DealStage) -> list[Deal]: ...
```

These speak entirely in **domain types** (`Company`, `Deal`, `DealStage`). The service layer type-hints against these Protocols ([services.py, L19](../src/myassets/services.py#L19), [services.py, L46](../src/myassets/services.py#L46)):

```python
class CompanyService:
    def __init__(self, company_repo: CompanyRepository) -> None:
        self._repo = company_repo

class DealService:
    def __init__(self, deal_repo: DealRepository) -> None:
        self._repo = deal_repo
```

Any object that structurally matches the Protocol can be injected — the SQLAlchemy implementation, an in-memory fake, a REST-backed client, or a mock. The service doesn't care.

In a fat-model approach, the model **is** the repository — `Deal.query.filter(...)` bakes SQLAlchemy into every call site.

---

## Benefit 4 — ORM ↔ Domain mapping keeps infrastructure contained

The SQLAlchemy implementations ([repositories.py, L53–L155](../src/myassets/repositories.py#L53-L155)) handle all ORM ↔ domain conversion in private `_to_domain` / `_to_orm` helpers:

```python
# repositories.py L63-83 — SqlAlchemyCompanyRepository._to_domain
@staticmethod
def _to_domain(row) -> Company:
    return Company(
        id=row.id,
        name=row.name,
        industry=row.industry,
        ...
        contacts=[
            Contact(id=c.id, first_name=c.first_name, ...)
            for c in row.contacts
        ],
    )
```

This mapping code is the **only place** where ORM objects and domain objects meet. If the database schema changes (e.g. a column is renamed, a table is split), the change is localised to these methods and never leaks into services or tests.

---

## Benefit 5 — Clearer file responsibilities

| Fat-model style | Domain/Service/Repository style |
|---|---|
| `models.py` — schema, relationships, business rules, queries, validation, helpers — all in one file | Each file has a single reason to change |
| Hard to know where to look for a given behaviour | Predictable locations: domain rule → `services.py`; schema change → `models.py`; query change → `repositories.py` |

In our project, the responsibilities are clearly distributed:

| Concern | Where it lives | Example |
|---|---|---|
| "What fields does a Deal have?" | [domain.py, L77–L88](../src/myassets/domain.py#L77-L88) | `Deal` dataclass |
| "How do we advance a deal?" | [services.py, L53–L73](../src/myassets/services.py#L53-L73) | `DealService.advance_deal` |
| "How do we store/fetch a deal?" | [repositories.py, L157–L230](../src/myassets/repositories.py#L157-L230) | `SqlAlchemyDealRepository` |
| "What does the DB table look like?" | [models.py, L185–L232](../src/myassets/models.py#L185-L232) | ORM `Deal` class |

---

## Benefit 6 — Services compose business operations cleanly

`DealService.total_pipeline_value` ([services.py, L82–L93](../src/myassets/services.py#L82-L93)) aggregates across multiple stages:

```python
def total_pipeline_value(self) -> Decimal:
    open_stages = [DealStage.LEAD, DealStage.QUALIFIED,
                   DealStage.PROPOSAL, DealStage.NEGOTIATION]
    total = Decimal("0.00")
    for stage in open_stages:
        for deal in self._repo.find_by_stage(stage):
            if deal.value is not None:
                total += deal.value
    return total
```

In a fat model this would either be a `@classmethod` on `Deal` that accepts a `session`, or a raw query tucked away in a manager. Here, the logic is:

- **Readable** — declarative list of "open" stages, simple loop.
- **Testable** — the unit test seeds three deals and asserts the total in 5 lines ([test_services.py, L168–L175](../tests/test_services.py#L168-L175)).
- **Portable** — works identically against any repository implementation.

---

## Trade-offs / when the fat-model approach wins

The domain/service/repository pattern is not free. It is worth being honest about the costs:

| Cost | Detail |
|---|---|
| **More files** | 4 files instead of 1–2. For trivial CRUD-only apps, this is over-engineering. |
| **Mapping boilerplate** | `_to_domain` / `_to_orm` methods in every repository implementation. Tools like `cattrs` or `dataclass-mapper` can reduce this. |
| **Enum duplication** | `DealStage` appears in both [domain.py, L22–L28](../src/myassets/domain.py#L22-L28) and [models.py, L77–L85](../src/myassets/models.py#L77-L85). This is deliberate (domain must not import infrastructure) but requires keeping them in sync. |
| **Steeper learning curve** | Contributors need to understand which layer to edit. Naming conventions and this document help. |

**Rule of thumb**: if the app has meaningful business rules (validation, state machines, calculations, projections), the domain/service/repository approach pays for itself quickly. If it's pure CRUD, a fat model is simpler.

---

## Summary

```
┌──────────────────────────────────────────────────────┐
│           tests/test_services.py                     │
│        (in-memory fakes, no DB, fast)                │
└───────────────┬──────────────────────────────────────┘
                │ depends on
┌───────────────▼──────────────────────────────────────┐
│           services.py                                │
│        (business rules, zero infra imports)           │
└───────────────┬──────────────────────────────────────┘
                │ depends on (via Protocol)
┌───────────────▼──────────────────────────────────────┐
│           domain.py              repositories.py     │
│        (plain dataclasses)    (Protocol interfaces)  │
└───────────────┬──────────────┬───────────────────────┘
                │              │ implemented by
                │   ┌──────────▼───────────────────────┐
                │   │  repositories.py (SqlAlchemy*)    │
                │   │  (maps ORM ↔ domain)              │
                │   └──────────┬───────────────────────┘
                │              │ depends on
                │   ┌──────────▼───────────────────────┐
                │   │       models.py                   │
                │   │  (SQLAlchemy ORM, DB schema)      │
                │   └──────────────────────────────────┘
                │
     Nothing below this line touches business logic
```

The dependency arrows point **inward** toward the domain. Infrastructure (database, ORM) lives at the outer edge. Business rules at the centre are isolated, testable, and portable. That is the core benefit.
