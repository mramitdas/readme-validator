from sqlalchemy import Column, String
from .base import VideoLinkBase


class MilfNut(VideoLinkBase):
    __tablename__ = "downloads"

    # Add site-specific fields here if needed, e.g.:
    # thumbnail_url = Column(String(500))
    # views = Column(Integer, default=0)
    domain = Column(String(255), nullable=False, default='milfnut')
