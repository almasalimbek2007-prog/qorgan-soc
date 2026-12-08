from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import CIDR
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class WatchlistEntry(Base):
    """Known-bad IP address or network (CIDR). Logins from these raise alerts."""

    __tablename__ = "ip_watchlist"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    network: Mapped[str] = mapped_column(CIDR, unique=True, nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    added_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
