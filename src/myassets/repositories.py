"""
Repository interfaces (Protocols) and a SQLAlchemy implementation.

The Protocol classes define the contract that the business/service layer
depends on.  The SqlAlchemy* classes are the concrete implementations that
know how to map between the ORM rows in models.py and the pure domain
objects in domain.py.
"""

from __future__ import annotations

from typing import Protocol

from myassets.domain import Company, Contact, Deal, DealStage

# ── keep models import inside the SA implementation so the Protocol
#    classes themselves stay free of SQLAlchemy ──


# ---------------------------------------------------------------------------
# Abstract repository interfaces (no DB knowledge here)
# ---------------------------------------------------------------------------


class CompanyRepository(Protocol):
    def get(self, company_id: str) -> Company: ...
    def save(self, company: Company) -> Company: ...
    def list_all(self) -> list[Company]: ...


class ContactRepository(Protocol):
    def get(self, contact_id: str) -> Contact: ...
    def save(self, contact: Contact) -> Contact: ...
    def find_by_company(self, company_id: str) -> list[Contact]: ...


class DealRepository(Protocol):
    def get(self, deal_id: str) -> Deal: ...
    def save(self, deal: Deal) -> Deal: ...
    def find_by_stage(self, stage: DealStage) -> list[Deal]: ...


# ---------------------------------------------------------------------------
# SQLAlchemy implementations (depend on models.py)
# ---------------------------------------------------------------------------


class SqlAlchemyCompanyRepository:
    """Maps between the SA `Company` ORM object and the domain `Company`."""

    def __init__(self, session):
        # session is sqlalchemy.orm.Session — imported lazily to keep the
        # module header free of SA for readability.
        self._session = session

    # -- helpers to convert between ORM ↔ domain --------------------------

    @staticmethod
    def _to_domain(row) -> Company:
        from myassets import models as m  # noqa: local import

        return Company(
            id=row.id,
            name=row.name,
            industry=row.industry,
            website=row.website,
            phone=row.phone,
            address=row.address,
            notes=row.notes,
            contacts=[
                Contact(
                    id=c.id,
                    first_name=c.first_name,
                    last_name=c.last_name,
                    email=c.email,
                    phone=c.phone,
                    job_title=c.job_title,
                    company_id=c.company_id,
                    is_active=c.is_active,
                    notes=c.notes,
                )
                for c in row.contacts
            ],
        )

    @staticmethod
    def _to_orm(domain: Company):
        from myassets import models as m

        row = m.Company(
            id=domain.id,
            name=domain.name,
            industry=domain.industry,
            website=domain.website,
            phone=domain.phone,
            address=domain.address,
            notes=domain.notes,
        )
        for c in domain.contacts:
            row.contacts.append(
                m.Contact(
                    id=c.id,
                    first_name=c.first_name,
                    last_name=c.last_name,
                    email=c.email,
                    phone=c.phone,
                    job_title=c.job_title,
                    is_active=c.is_active,
                    notes=c.notes,
                )
            )
        return row

    # -- public interface --------------------------------------------------

    def get(self, company_id: str) -> Company:
        from myassets import models as m

        row = (
            self._session.query(m.Company)
            .filter(m.Company.id == company_id)
            .one()
        )
        return self._to_domain(row)

    def save(self, company: Company) -> Company:
        from myassets import models as m

        existing = (
            self._session.query(m.Company)
            .filter(m.Company.id == company.id)
            .one_or_none()
        )
        if existing is None:
            row = self._to_orm(company)
            self._session.add(row)
        else:
            existing.name = company.name
            existing.industry = company.industry
            existing.website = company.website
            existing.phone = company.phone
            existing.address = company.address
            existing.notes = company.notes
            row = existing

        self._session.flush()
        return self._to_domain(row)

    def list_all(self) -> list[Company]:
        from myassets import models as m

        rows = self._session.query(m.Company).all()
        return [self._to_domain(r) for r in rows]


class SqlAlchemyDealRepository:
    """Maps between the SA `Deal` ORM object and the domain `Deal`."""

    def __init__(self, session):
        self._session = session

    @staticmethod
    def _to_domain(row) -> Deal:
        from myassets.domain import DealStage as DS

        return Deal(
            id=row.id,
            title=row.title,
            description=row.description,
            stage=DS(row.stage.value),
            value=row.value,
            currency=row.currency,
            expected_close_date=row.expected_close_date,
            company_id=row.company_id,
            contact_id=row.contact_id,
            notes=row.notes,
        )

    def get(self, deal_id: str) -> Deal:
        from myassets import models as m

        row = (
            self._session.query(m.Deal)
            .filter(m.Deal.id == deal_id)
            .one()
        )
        return self._to_domain(row)

    def save(self, deal: Deal) -> Deal:
        from myassets import models as m

        existing = (
            self._session.query(m.Deal)
            .filter(m.Deal.id == deal.id)
            .one_or_none()
        )
        if existing is None:
            row = m.Deal(
                id=deal.id,
                title=deal.title,
                description=deal.description,
                stage=m.DealStage(deal.stage.value),
                value=deal.value,
                currency=deal.currency,
                expected_close_date=deal.expected_close_date,
                company_id=deal.company_id,
                contact_id=deal.contact_id,
                notes=deal.notes,
            )
            self._session.add(row)
        else:
            existing.title = deal.title
            existing.stage = m.DealStage(deal.stage.value)
            existing.value = deal.value
            existing.notes = deal.notes
            row = existing

        self._session.flush()
        return self._to_domain(row)

    def find_by_stage(self, stage: DealStage) -> list[Deal]:
        from myassets import models as m

        rows = (
            self._session.query(m.Deal)
            .filter(m.Deal.stage == m.DealStage(stage.value))
            .all()
        )
        return [self._to_domain(r) for r in rows]
