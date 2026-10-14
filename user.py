from sqlalchemy import (
    String,
    Boolean,
    TIMESTAMP
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(
        primary_key=True
    )

    user_name: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    wechat_openid: Mapped[str | None] = mapped_column(
        String(100),
        unique=True
    )

    avatar_url_weixin: Mapped[str | None]

    sex: Mapped[str | None]

    age_range: Mapped[str | None]

    occupation: Mapped[str | None]

    location: Mapped[str | None]

    country: Mapped[str | None]

    invite_code: Mapped[str | None] = mapped_column(
        String(20),
        unique=True
    )

    role: Mapped[str] = mapped_column(
        default="user"
    )

    is_couple_linked: Mapped[bool] = mapped_column(
        Boolean,
        default=False
    )

    relationship_status: Mapped[str | None]

    relationship_length: Mapped[str | None]

    long_distance: Mapped[bool] = mapped_column(
        Boolean,
        default=False
    )

    created_at: Mapped[TIMESTAMP | None]

    last_login_at: Mapped[TIMESTAMP | None]