from datetime import datetime
from uuid import UUID, uuid4
from sqlalchemy import (
    String,
    Text,
    Boolean,
    DateTime,
    Uuid
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4
    )

    user_name: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    wechat_openid: Mapped[str | None] = mapped_column(
        String(100).with_variant(String(100, collation="utf8mb4_bin"), "mysql"),
        unique=True
    )

    # Closed accounts retain their historical UUID. On explicit re-registration,
    # move the existing provider identity out of the unique current-login slot.
    # Retention/erasure of this identity remains subject to G04/G05.
    closed_at: Mapped[datetime | None] = mapped_column(DateTime())
    closed_wechat_openid: Mapped[str | None] = mapped_column(
        String(100).with_variant(String(100, collation="utf8mb4_bin"), "mysql")
    )

    avatar_url_weixin: Mapped[str | None] = mapped_column(String().with_variant(Text(), "mysql"))

    sex: Mapped[str | None] = mapped_column(String().with_variant(String(32), "mysql"))

    age_range: Mapped[str | None] = mapped_column(String().with_variant(String(32), "mysql"))

    occupation: Mapped[str | None] = mapped_column(String().with_variant(String(255), "mysql"))

    location: Mapped[str | None] = mapped_column(String().with_variant(String(255), "mysql"))

    country: Mapped[str | None] = mapped_column(String().with_variant(String(100), "mysql"))

    invite_code: Mapped[str | None] = mapped_column(
        String(20).with_variant(String(20, collation="utf8mb4_bin"), "mysql"),
        unique=True
    )

    role: Mapped[str] = mapped_column(
        String().with_variant(String(32), "mysql"),
        default="user"
    )

    is_couple_linked: Mapped[bool] = mapped_column(
        Boolean,
        default=False
    )

    relationship_status: Mapped[str | None] = mapped_column(String().with_variant(String(64), "mysql"))

    relationship_length: Mapped[str | None] = mapped_column(String().with_variant(String(64), "mysql"))

    long_distance: Mapped[bool] = mapped_column(
        Boolean,
        default=False
    )

    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
