# models/utils.py - Utility models (e.g., Meta for domain metadata)

from sqlalchemy import Column, Integer, String, DateTime, func
from ..db.database import Base  # Import Base from db.py (adjust path if needed)


# Meta model (table: meta) - Stores metadata for domains/links
class Meta(Base):
    __tablename__ = "meta"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    domain = Column(String(255), unique=True, nullable=False, index=True)
    link = Column(String(500), index=True, nullable=False)
    host_url = Column(String(255), nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )
