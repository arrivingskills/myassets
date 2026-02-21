"""
CRM Domain Model — SQLAlchemy ORM

A small-business Customer Relationship Management system with the
following entities:

    Company     – businesses you sell to or partner with
    Contact     – individual people (linked to a company or standalone)
    Deal        – sales opportunities / pipeline items
    Activity    – calls, emails, meetings tied to a contact or deal
    Product     – products / services your business offers
    DealProduct – line items linking products to deals (with qty & price)
    Tag         – free-form labels for organising contacts
    ContactTag  – many-to-many join between contacts and tags

Import `engine`, `SessionLocal`, and the model classes from elsewhere in
the app.  Run this module directly (`python -m myassets.models`) to
create the SQLite database with all tables.
"""

from __future__ import annotations

import enum
from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    func,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    relationship,
    sessionmaker,
)

# ---------------------------------------------------------------------------
# Database setup
# ---------------------------------------------------------------------------

DATABASE_URL = "sqlite:///crm.db"

engine = create_engine(DATABASE_URL, echo=False)
SessionLocal: sessionmaker[Session] = sessionmaker(bind=engine)


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------


class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class DealStage(str, enum.Enum):
    """Pipeline stages a deal moves through."""

    LEAD = "lead"
    QUALIFIED = "qualified"
    PROPOSAL = "proposal"
    NEGOTIATION = "negotiation"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"


class ActivityType(str, enum.Enum):
    """Types of logged activities."""

    CALL = "call"
    EMAIL = "email"
    MEETING = "meeting"
    NOTE = "note"
    TASK = "task"


# ---------------------------------------------------------------------------
# 1. Company
# ---------------------------------------------------------------------------


class Company(Base):
    """A business or organisation you have a relationship with."""

    # __tablename__ = "companies"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    industry: Mapped[str | None] = mapped_column(String(100))
    website: Mapped[str | None] = mapped_column(String(300))
    phone: Mapped[str | None] = mapped_column(String(40))
    address: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    # relationships
    contacts: Mapped[list[Contact]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )
    deals: Mapped[list[Deal]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Company {self.name!r}>"


# ---------------------------------------------------------------------------
# 2. Contact
# ---------------------------------------------------------------------------


class Contact(Base):
    """An individual person — may belong to a company."""

    # __tablename__ = "contacts"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str | None] = mapped_column(String(254), unique=True)
    phone: Mapped[str | None] = mapped_column(String(40))
    job_title: Mapped[str | None] = mapped_column(String(150))
    company_id: Mapped[str | None] = mapped_column(
        ForeignKey("companies.id"), index=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    # relationships
    company: Mapped[Company | None] = relationship(back_populates="contacts")
    activities: Mapped[list[Activity]] = relationship(
        back_populates="contact", cascade="all, delete-orphan"
    )
    deals: Mapped[list[Deal]] = relationship(back_populates="contact")
    contact_tags: Mapped[list[ContactTag]] = relationship(
        back_populates="contact", cascade="all, delete-orphan"
    )

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    def __repr__(self) -> str:
        return f"<Contact {self.full_name!r}>"


# ---------------------------------------------------------------------------
# 3. Deal
# ---------------------------------------------------------------------------


class Deal(Base):
    """A sales opportunity moving through the pipeline."""

    # __tablename__ = "deals"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    stage: Mapped[DealStage] = mapped_column(
        Enum(DealStage), default=DealStage.LEAD, nullable=False
    )
    value: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3), default="GBP")
    expected_close_date: Mapped[date | None] = mapped_column(Date)
    company_id: Mapped[str | None] = mapped_column(
        ForeignKey("companies.id"), index=True
    )
    contact_id: Mapped[str | None] = mapped_column(
        ForeignKey("contacts.id"), index=True
    )
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    # relationships
    company: Mapped[Company | None] = relationship(back_populates="deals")
    contact: Mapped[Contact | None] = relationship(back_populates="deals")
    activities: Mapped[list[Activity]] = relationship(
        back_populates="deal", cascade="all, delete-orphan"
    )
    deal_products: Mapped[list[DealProduct]] = relationship(
        back_populates="deal", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Deal {self.title!r} ({self.stage.value})>"


# ---------------------------------------------------------------------------
# 4. Activity
# ---------------------------------------------------------------------------


class Activity(Base):
    """A logged interaction — call, email, meeting, note, or task."""

    # __tablename__ = "activities"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    activity_type: Mapped[ActivityType] = mapped_column(
        Enum(ActivityType), nullable=False
    )
    subject: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    is_done: Mapped[bool] = mapped_column(Boolean, default=False)
    contact_id: Mapped[str | None] = mapped_column(
        ForeignKey("contacts.id"), index=True
    )
    deal_id: Mapped[str | None] = mapped_column(
        ForeignKey("deals.id"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    # relationships
    contact: Mapped[Contact | None] = relationship(
        back_populates="activities"
    )
    deal: Mapped[Deal | None] = relationship(back_populates="activities")

    def __repr__(self) -> str:
        return f"<Activity {self.activity_type.value}: {self.subject!r}>"


# ---------------------------------------------------------------------------
# 5. Product
# ---------------------------------------------------------------------------


class Product(Base):
    """A product or service your business sells."""

    # __tablename__ = "products"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    sku: Mapped[str | None] = mapped_column(String(50), unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )
    currency: Mapped[str] = mapped_column(String(3), default="GBP")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    # relationships
    deal_products: Mapped[list[DealProduct]] = relationship(
        back_populates="product"
    )

    def __repr__(self) -> str:
        return f"<Product {self.name!r} @ {self.unit_price}>"


# ---------------------------------------------------------------------------
# 6. DealProduct (line items)
# ---------------------------------------------------------------------------


class DealProduct(Base):
    """A line item linking a product to a deal with quantity and price."""

    # __tablename__ = "deal_products"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    deal_id: Mapped[str] = mapped_column(
        ForeignKey("deals.id"), nullable=False, index=True
    )
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id"), nullable=False, index=True
    )
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )
    discount_pct: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), default=Decimal("0.00")
    )

    # relationships
    deal: Mapped[Deal] = relationship(back_populates="deal_products")
    product: Mapped[Product] = relationship(back_populates="deal_products")

    @property
    def line_total(self) -> Decimal:
        """Net line total after discount."""
        return self.quantity * self.unit_price * (1 - self.discount_pct / 100)

    def __repr__(self) -> str:
        return f"<DealProduct deal={self.deal_id!r} product={self.product_id!r} qty={self.quantity}>"


# ---------------------------------------------------------------------------
# 7. Tag
# ---------------------------------------------------------------------------


class Tag(Base):
    """A free-form label for organising contacts (e.g. 'VIP', 'Supplier')."""

    # __tablename__ = "tags"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    name: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True
    )
    colour: Mapped[str | None] = mapped_column(String(7))  # hex, e.g. #FF5733

    contact_tags: Mapped[list[ContactTag]] = relationship(
        back_populates="tag", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Tag {self.name!r}>"


# ---------------------------------------------------------------------------
# 8. ContactTag (many-to-many join)
# ---------------------------------------------------------------------------


class ContactTag(Base):
    """Associates a contact with a tag."""

    # __tablename__ = "contact_tags"
    __table_args__ = (
        UniqueConstraint("contact_id", "tag_id", name="uq_contact_tag"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    contact_id: Mapped[str] = mapped_column(
        ForeignKey("contacts.id"), nullable=False, index=True
    )
    tag_id: Mapped[str] = mapped_column(
        ForeignKey("tags.id"), nullable=False, index=True
    )

    contact: Mapped[Contact] = relationship(back_populates="contact_tags")
    tag: Mapped[Tag] = relationship(back_populates="contact_tags")

    def __repr__(self) -> str:
        return f"<ContactTag contact={self.contact_id!r} tag={self.tag_id!r}>"


# ---------------------------------------------------------------------------
# Database creation helper
# ---------------------------------------------------------------------------


def init_db() -> None:
    """Create all tables in the database."""
    Base.metadata.create_all(bind=engine)
    print(f"Database created at {DATABASE_URL}")


if __name__ == "__main__":
    init_db()
