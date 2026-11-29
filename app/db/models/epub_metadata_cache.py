"""Disposable parsed EPUB metadata stored outside the Calibre library."""

from sqlalchemy import Column, Integer, String, Text

from .users_books import Base


class EpubMetadataCache(Base):
    __tablename__ = 'epub_metadata_cache'

    library = Column(Text, primary_key=True)
    book_id = Column(Integer, primary_key=True)
    fingerprint = Column(String(64), nullable=False)
    payload = Column(Text, nullable=False)


class EpubMetadataReviewDecision(Base):
    __tablename__ = 'epub_metadata_review_decisions'

    library = Column(Text, primary_key=True)
    book_id = Column(Integer, primary_key=True)
    revision = Column(String(64), nullable=False)
