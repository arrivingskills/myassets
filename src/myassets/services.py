"""
Business / service layer — depends ONLY on domain.py and the repository
Protocols.  Zero SQLAlchemy imports anywhere in this file.
"""

from __future__ import annotations

from decimal import Decimal

from myassets.domain import Company, Contact, Deal, DealStage
from myassets.repositories import CompanyRepository, DealRepository


class CompanyService:
    """Use cases related to companies and their contacts."""

    def __init__(self, company_repo: CompanyRepository) -> None:
        self._repo = company_repo

    def get_company(self, company_id: str) -> Company:
        return self._repo.get(company_id)

    def add_contact(
        self,
        company_id: str,
        first_name: str,
        last_name: str,
        email: str | None = None,
    ) -> Company:
        company = self._repo.get(company_id)
        contact = Contact(
            first_name=first_name,
            last_name=last_name,
            email=email,
            company_id=company_id,
        )
        company.contacts.append(contact)
        return self._repo.save(company)

    def list_companies(self) -> list[Company]:
        return self._repo.list_all()


class DealService:
    """Use cases related to the sales pipeline."""

    def __init__(self, deal_repo: DealRepository) -> None:
        self._repo = deal_repo

    def advance_deal(self, deal_id: str) -> Deal:
        """Move a deal to the next pipeline stage (simple linear progression)."""
        deal = self._repo.get(deal_id)

        order = [
            DealStage.LEAD,
            DealStage.QUALIFIED,
            DealStage.PROPOSAL,
            DealStage.NEGOTIATION,
            DealStage.CLOSED_WON,
        ]

        if deal.stage == DealStage.CLOSED_LOST:
            raise ValueError("Cannot advance a lost deal")

        try:
            idx = order.index(deal.stage)
        except ValueError:
            raise ValueError(f"Unexpected stage: {deal.stage}")

        if idx + 1 >= len(order):
            raise ValueError("Deal is already at the final stage")

        deal.stage = order[idx + 1]
        return self._repo.save(deal)

    def close_deal_as_lost(self, deal_id: str, reason: str) -> Deal:
        deal = self._repo.get(deal_id)
        deal.stage = DealStage.CLOSED_LOST
        deal.notes = (deal.notes or "") + f"\nLost: {reason}"
        return self._repo.save(deal)

    def total_pipeline_value(self) -> Decimal:
        """Sum value of all open deals (not closed_won / closed_lost)."""
        open_stages = [
            DealStage.LEAD,
            DealStage.QUALIFIED,
            DealStage.PROPOSAL,
            DealStage.NEGOTIATION,
        ]
        total = Decimal("0.00")
        for stage in open_stages:
            for deal in self._repo.find_by_stage(stage):
                if deal.value is not None:
                    total += deal.value
        return total
