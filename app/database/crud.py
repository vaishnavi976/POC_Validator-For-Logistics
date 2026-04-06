from sqlalchemy.orm import Session
from app.database.models import ValidDocket, POCRecord


def is_valid_docket(db: Session, docket_id: str) -> bool:
    """Check whether the given docket_id exists in the valid_dockets table."""
    record = db.query(ValidDocket).filter(ValidDocket.docket_id == docket_id).first()
    return record is not None


def create_poc_record(db: Session, docket_id: str, image_url: str, status: str = "Accepted") -> POCRecord:
    """Insert a new accepted POC record into poc_records."""
    poc = POCRecord(
        docket_id=docket_id,
        image_url=image_url,
        status=status,
    )
    db.add(poc)
    db.commit()
    db.refresh(poc)
    return poc


def insert_valid_docket(db: Session, docket_id: str) -> ValidDocket:
    """Insert a docket ID into valid_dockets (used by seed script)."""
    existing = db.query(ValidDocket).filter(ValidDocket.docket_id == docket_id).first()
    if existing:
        return existing
    docket = ValidDocket(docket_id=docket_id)
    db.add(docket)
    db.commit()
    db.refresh(docket)
    return docket
