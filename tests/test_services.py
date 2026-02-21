"""
Unit tests for the service layer.

These use trivial in-memory fakes that satisfy the repository Protocols,
proving that the business logic works with zero database involvement.
"""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

import pytest

from myassets.domain import Company, Contact, Deal, DealStage
from myassets.services import CompanyService, DealService


# ---------------------------------------------------------------------------
# In-memory fake repositories
# ---------------------------------------------------------------------------


class InMemoryCompanyRepository:
    def __init__(self) -> None:
        self._store: dict[str, Company] = {}

    def get(self, company_id: str) -> Company:
        try:
            return self._store[company_id]
        except KeyError:
            raise LookupError(f"Company {company_id!r} not found")

    def save(self, company: Company) -> Company:
        if company.id is None:
            company.id = str(uuid4())
        self._store[company.id] = company
        return company

    def list_all(self) -> list[Company]:
        return list(self._store.values())


class InMemoryDealRepository:
    def __init__(self) -> None:
        self._store: dict[str, Deal] = {}

    def get(self, deal_id: str) -> Deal:
        try:
            return self._store[deal_id]
        except KeyError:
            raise LookupError(f"Deal {deal_id!r} not found")

    def save(self, deal: Deal) -> Deal:
        if deal.id is None:
            deal.id = str(uuid4())
        self._store[deal.id] = deal
        return deal

    def find_by_stage(self, stage: DealStage) -> list[Deal]:
        return [d for d in self._store.values() if d.stage == stage]


# ---------------------------------------------------------------------------
# CompanyService tests
# ---------------------------------------------------------------------------


class TestCompanyService:
    def _seed_company(self, repo: InMemoryCompanyRepository) -> Company:
        company = Company(id="c-1", name="Acme Ltd", industry="Manufacturing")
        repo.save(company)
        return company

    def test_get_company(self) -> None:
        repo = InMemoryCompanyRepository()
        self._seed_company(repo)
        svc = CompanyService(repo)

        result = svc.get_company("c-1")

        assert result.name == "Acme Ltd"

    def test_add_contact_appends_to_company(self) -> None:
        repo = InMemoryCompanyRepository()
        self._seed_company(repo)
        svc = CompanyService(repo)

        updated = svc.add_contact("c-1", "Alice", "Smith", "alice@acme.com")

        assert len(updated.contacts) == 1
        assert updated.contacts[0].full_name == "Alice Smith"
        assert updated.contacts[0].email == "alice@acme.com"

    def test_add_multiple_contacts(self) -> None:
        repo = InMemoryCompanyRepository()
        self._seed_company(repo)
        svc = CompanyService(repo)

        svc.add_contact("c-1", "Alice", "Smith")
        updated = svc.add_contact("c-1", "Bob", "Jones")

        assert len(updated.contacts) == 2

    def test_list_companies(self) -> None:
        repo = InMemoryCompanyRepository()
        repo.save(Company(id="1", name="A"))
        repo.save(Company(id="2", name="B"))
        svc = CompanyService(repo)

        assert len(svc.list_companies()) == 2


# ---------------------------------------------------------------------------
# DealService tests
# ---------------------------------------------------------------------------


class TestDealService:
    @staticmethod
    def _make_deal(**overrides) -> Deal:
        defaults = dict(
            id="d-1",
            title="Big Deal",
            stage=DealStage.LEAD,
            value=Decimal("10000.00"),
        )
        defaults.update(overrides)
        return Deal(**defaults)

    def test_advance_deal_from_lead_to_qualified(self) -> None:
        repo = InMemoryDealRepository()
        repo.save(self._make_deal())
        svc = DealService(repo)

        result = svc.advance_deal("d-1")

        assert result.stage == DealStage.QUALIFIED

    def test_advance_deal_multiple_stages(self) -> None:
        repo = InMemoryDealRepository()
        repo.save(self._make_deal())
        svc = DealService(repo)

        svc.advance_deal("d-1")          # → qualified
        svc.advance_deal("d-1")          # → proposal
        result = svc.advance_deal("d-1")  # → negotiation

        assert result.stage == DealStage.NEGOTIATION

    def test_cannot_advance_lost_deal(self) -> None:
        repo = InMemoryDealRepository()
        repo.save(self._make_deal(stage=DealStage.CLOSED_LOST))
        svc = DealService(repo)

        with pytest.raises(ValueError, match="Cannot advance a lost deal"):
            svc.advance_deal("d-1")

    def test_cannot_advance_past_closed_won(self) -> None:
        repo = InMemoryDealRepository()
        repo.save(self._make_deal(stage=DealStage.CLOSED_WON))
        svc = DealService(repo)

        with pytest.raises(ValueError, match="final stage"):
            svc.advance_deal("d-1")

    def test_close_deal_as_lost(self) -> None:
        repo = InMemoryDealRepository()
        repo.save(self._make_deal(stage=DealStage.PROPOSAL))
        svc = DealService(repo)

        result = svc.close_deal_as_lost("d-1", "Budget cut")

        assert result.stage == DealStage.CLOSED_LOST
        assert "Lost: Budget cut" in (result.notes or "")

    def test_total_pipeline_value(self) -> None:
        repo = InMemoryDealRepository()
        repo.save(Deal(id="1", title="A", stage=DealStage.LEAD, value=Decimal("1000")))
        repo.save(Deal(id="2", title="B", stage=DealStage.PROPOSAL, value=Decimal("2000")))
        repo.save(Deal(id="3", title="C", stage=DealStage.CLOSED_WON, value=Decimal("9999")))
        svc = DealService(repo)

        assert svc.total_pipeline_value() == Decimal("3000")

    def test_pipeline_value_ignores_none_values(self) -> None:
        repo = InMemoryDealRepository()
        repo.save(Deal(id="1", title="A", stage=DealStage.LEAD, value=None))
        repo.save(Deal(id="2", title="B", stage=DealStage.LEAD, value=Decimal("500")))
        svc = DealService(repo)

        assert svc.total_pipeline_value() == Decimal("500")
