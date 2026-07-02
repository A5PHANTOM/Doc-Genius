from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.dialects.sqlite import JSON

from app.db import Base


class Run(Base):
    __tablename__ = "runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    repo_path = Column(String, nullable=False)
    status = Column(
        String,
        default="pending",
        nullable=False,
    )
    output_format = Column(String, default="single_readme")
    max_rounds = Column(Integer, default=3)
    rounds_taken = Column(Integer, default=0)
    final_docs = Column(Text, default="")
    doc_variants = Column(JSON, default=list)
    transcript = Column(JSON, default=list)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
