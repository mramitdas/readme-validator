# models.py - SQLAlchemy ORM models for SwiftGrab video downloader
# Generalized VideoLink as abstract base, with site-specific tables: incestflix & milfnut

from sqlalchemy import Column, Integer, String, DateTime, Enum, func
from sqlalchemy.ext.declarative import declarative_base, declared_attr
from enum import Enum as PyEnum

from ..db.database import Base


class StatusEnum(PyEnum):
    Done = "Done"
    Pending = "Pending"
    Failed = "Failed"


# Abstract base model for video links (common fields across sites)
class VideoLinkBase(Base):
    __abstract__ = True  # Makes this an abstract base - no table created

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    link = Column(String(500), unique=True, nullable=False, index=True)  # URL to video
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )
    status = Column(
        Enum(StatusEnum, name="status_enum_new", native_enum=True),  # Explicit name fixes qualname lookup
        default=StatusEnum.Pending,
        nullable=False,
        index=True,
    )
