from sqlalchemy import Column, Integer, String, DateTime, func
from app.database.db import Base


class ValidDocket(Base):
    """Stores pre-approved docket IDs that are considered valid."""

    __tablename__ = "valid_dockets"

    id = Column(Integer, primary_key=True, index=True)
    docket_id = Column(String, unique=True, nullable=False, index=True)


class POCRecord(Base):
    """Stores accepted POC submission records."""

    __tablename__ = "poc_records"

    id = Column(Integer, primary_key=True, index=True)
    docket_id = Column(String, nullable=False, index=True)
    image_url = Column(String, nullable=False)
    status = Column(String, nullable=False, default="Accepted")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
