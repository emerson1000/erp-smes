
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Integer, Numeric, ForeignKey, DateTime, func
from app.core.db import Base

class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int] = mapped_column(Integer, index=True)
    name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)

class Invoice(Base):
    __tablename__ = "invoices"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int] = mapped_column(Integer, index=True)
    customer_id: Mapped[int] = mapped_column(Integer, ForeignKey("customers.id"))
    total: Mapped[float] = mapped_column(Numeric(12,2), default=0)
    status: Mapped[str] = mapped_column(String(32), default="draft")
    issued_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=func.now())

class InvoiceLine(Base):
    __tablename__ = "invoice_lines"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    invoice_id: Mapped[int] = mapped_column(Integer, ForeignKey("invoices.id", ondelete="CASCADE"))
    product_id: Mapped[int] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    qty: Mapped[float] = mapped_column(Numeric(14,4))
    price: Mapped[float] = mapped_column(Numeric(12,2))
    tax_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Integer, Numeric, ForeignKey, DateTime, func
from app.core.db import Base

class Tax(Base):
    __tablename__ = "taxes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int] = mapped_column(Integer, index=True)
    name: Mapped[str] = mapped_column(String(64))
    rate: Mapped[float] = mapped_column(Numeric(6,4))

class Quote(Base):
    __tablename__ = "quotes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int] = mapped_column(Integer, index=True)
    customer_id: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32), default="draft")
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=func.now())

class QuoteLine(Base):
    __tablename__ = "quote_lines"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    quote_id: Mapped[int] = mapped_column(Integer, ForeignKey("quotes.id"))
    product_id: Mapped[int] = mapped_column(Integer)
    qty: Mapped[float] = mapped_column(Numeric(14,4))
    price: Mapped[float] = mapped_column(Numeric(12,2))
    tax_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

class SalesOrder(Base):
    __tablename__ = "sales_orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int] = mapped_column(Integer, index=True)
    customer_id: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32), default="draft")
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=func.now())

class SOLine(Base):
    __tablename__ = "so_lines"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(Integer, ForeignKey("sales_orders.id"))
    product_id: Mapped[int] = mapped_column(Integer)
    qty: Mapped[float] = mapped_column(Numeric(14,4))
    price: Mapped[float] = mapped_column(Numeric(12,2))
    tax_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

class CreditNote(Base):
    __tablename__ = "credit_notes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    invoice_id: Mapped[int] = mapped_column(Integer)
    amount: Mapped[float] = mapped_column(Numeric(12,2))
    reason: Mapped[str] = mapped_column(String(255))

class DebitNote(Base):
    __tablename__ = "debit_notes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    invoice_id: Mapped[int] = mapped_column(Integer)
    amount: Mapped[float] = mapped_column(Numeric(12,2))
    reason: Mapped[str] = mapped_column(String(255))
