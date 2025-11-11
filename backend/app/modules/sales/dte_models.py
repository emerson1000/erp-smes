
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Integer, String, DateTime, Numeric, ForeignKey, func, Boolean
from app.core.db import Base

class CAF(Base):
    __tablename__ = "caf"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int] = mapped_column(Integer, index=True)
    tipo_dte: Mapped[int] = mapped_column(Integer)  # 33, 34, etc.
    from_folio: Mapped[int] = mapped_column(Integer)
    to_folio: Mapped[int] = mapped_column(Integer)
    xml: Mapped[str] = mapped_column(String)

class Folio(Base):
    __tablename__ = "folios"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int] = mapped_column(Integer, index=True)
    tipo_dte: Mapped[int] = mapped_column(Integer)
    folio: Mapped[int] = mapped_column(Integer, index=True)
    used: Mapped[bool] = mapped_column(Boolean, default=False)

class DTERecord(Base):
    __tablename__ = "dte_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    invoice_id: Mapped[int] = mapped_column(Integer, index=True)
    track_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str | None] = mapped_column(String(32), nullable=True)  # ENVIADO/ACEPTADO/RECHAZADO/REPARO
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=func.now())

# --- PRO+ fields for TED/QR/XML storage ---
from sqlalchemy import String, Text
from sqlalchemy.orm import mapped_column
try:
    setattr(DTERecord, "ted_hash", mapped_column(String(512), nullable=True))
    setattr(DTERecord, "qr_url", mapped_column(String(1024), nullable=True))
    setattr(DTERecord, "xml_signed", mapped_column(Text, nullable=True))
except Exception:
    pass


from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Integer, String, DateTime, ForeignKey, func

class DTERetryLog(Base):
    __tablename__ = "dte_retry_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dte_id: Mapped[int] = mapped_column(Integer, ForeignKey("dte_records.id"), index=True)
    attempted_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=func.now())
    track_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str | None] = mapped_column(String(32), nullable=True)

# Retry metadata on DTERecord
try:
    from sqlalchemy import String, DateTime
    setattr(DTERecord, "last_retry_at", mapped_column(DateTime(timezone=True), nullable=True))
    setattr(DTERecord, "last_track_id", mapped_column(String(64), nullable=True))
except Exception:
    pass
