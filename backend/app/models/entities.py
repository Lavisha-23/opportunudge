
from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Float,
    Table,
    Column,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def now():
    return datetime.now(timezone.utc)


chat_members = Table(
    "chat_members",
    Base.metadata,
    Column(
        "chat_id",
        ForeignKey("chats.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "user_id",
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True
    )
    full_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_online: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=now
    )

    interests: Mapped[list["UserInterest"]] = relationship(
        back_populates="user",
        cascade="all,delete-orphan",
    )

    preferences: Mapped["UserPreference | None"] = relationship(
        back_populates="user",
        cascade="all,delete-orphan",
        uselist=False,
    )


class UserInterest(Base):
    __tablename__ = "user_interests"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    interest: Mapped[str] = mapped_column(String(80))

    # Retained temporarily for migration and existing-data preservation.
    preferred_categories: Mapped[str] = mapped_column(
        String(300),
        default="Internship,Job,Hackathon",
    )

    user: Mapped[User] = relationship(back_populates="interests")


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
    )

    preferred_categories: Mapped[str] = mapped_column(
        String(300),
        default="Internship,Job,Hackathon",
    )

    user: Mapped[User] = relationship(back_populates="preferences")


class Chat(Base):
    __tablename__ = "chats"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(140))
    is_group: Mapped[bool] = mapped_column(Boolean, default=False)

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=now
    )

    members: Mapped[list[User]] = relationship(secondary=chat_members)
    messages: Mapped[list["Message"]] = relationship(
        back_populates="chat",
        cascade="all,delete-orphan",
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    chat_id: Mapped[int] = mapped_column(
        ForeignKey("chats.id", ondelete="CASCADE"),
        index=True,
    )
    sender_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    content: Mapped[str] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=now
    )
    is_opportunity: Mapped[bool] = mapped_column(Boolean, default=False)
    processed: Mapped[bool] = mapped_column(Boolean, default=False)

    chat: Mapped[Chat] = relationship(back_populates="messages")


class Opportunity(Base):
    __tablename__ = "opportunities"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    message_id: Mapped[int | None] = mapped_column(
        ForeignKey("messages.id", ondelete="SET NULL"),
        nullable=True,
    )

    title: Mapped[str] = mapped_column(String(220))
    description: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(40), index=True)

    deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )

    application_link: Mapped[str | None] = mapped_column(
        String(1000), nullable=True
    )
    organizer: Mapped[str | None] = mapped_column(
        String(180), nullable=True
    )
    location: Mapped[str | None] = mapped_column(
        String(180), nullable=True
    )
    eligibility: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    urgency_score: Mapped[float] = mapped_column(Float, default=0)
    relevance_score: Mapped[float] = mapped_column(Float, default=0)
    priority_score: Mapped[float] = mapped_column(Float, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=now
    )



class UserOpportunity(Base):
    __tablename__ = "user_opportunities"

    __table_args__ = (
        UniqueConstraint("user_id", "opportunity_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    opportunity_id: Mapped[int] = mapped_column(
        ForeignKey("opportunities.id", ondelete="CASCADE"),
        index=True,
    )

    saved: Mapped[bool] = mapped_column(Boolean, default=False)
    ignored: Mapped[bool] = mapped_column(Boolean, default=False)

    # Personal scores for each student
    relevance_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    urgency_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    priority_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )



class Reminder(Base):
    __tablename__ = "reminders"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    opportunity_id: Mapped[int] = mapped_column(
        ForeignKey("opportunities.id", ondelete="CASCADE")
    )

    remind_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True
    )

    sent: Mapped[bool] = mapped_column(Boolean, default=False)
    completed: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    repeat_minutes: Mapped[int] = mapped_column(Integer, default=1440)

    next_notify_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    last_notified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    notification_count: Mapped[int] = mapped_column(Integer, default=0)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    title: Mapped[str] = mapped_column(String(180))
    body: Mapped[str] = mapped_column(Text)
    read: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=now
    )


class CalendarAccount(Base):
    __tablename__ = "calendar_accounts"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
    )

    encrypted_refresh_token: Mapped[str] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=now
    )


class ImportedNotification(Base):
    __tablename__ = "imported_notifications"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    source_package: Mapped[str] = mapped_column(String(180))
    source_title: Mapped[str] = mapped_column(String(300), default="")
    content: Mapped[str] = mapped_column(Text)

    content_hash: Mapped[str] = mapped_column(
        String(64), unique=True, index=True
    )

    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=now
    )

    processed: Mapped[bool] = mapped_column(Boolean, default=False)


class NotificationPreference(Base):
    __tablename__ = "notification_preferences"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
    )

    opportunity_alerts: Mapped[bool] = mapped_column(
        Boolean, default=True
    )
    deadline_reminders: Mapped[bool] = mapped_column(
        Boolean, default=True
    )
    daily_digest: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    quiet_hours_enabled: Mapped[bool] = mapped_column(
        Boolean, default=False
    )
    quiet_hours_start: Mapped[str] = mapped_column(
        String(5), default="22:00"
    )
    quiet_hours_end: Mapped[str] = mapped_column(
        String(5), default="08:00"
    )

