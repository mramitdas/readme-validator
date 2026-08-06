# setting.py - SQLAlchemy ORM model for persisted runtime settings

from sqlalchemy import Column, DateTime, Integer, String, func

from ..db.database import Base


class AppSetting(Base):
    __tablename__ = "app_settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(String(500), nullable=False, default="")
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )