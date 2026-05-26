from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.utcnow()


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    nickname: Mapped[str | None] = mapped_column(String(64), nullable=True)
    avatar: Mapped[str | None] = mapped_column(String(512), nullable=True)
    identity_public_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    identity_key_fingerprint: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(16), default="offline")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    friends: Mapped[list["Friend"]] = relationship(
        "Friend",
        back_populates="user",
        cascade="all, delete-orphan",
        foreign_keys="Friend.user_id",
    )
    friend_of: Mapped[list["Friend"]] = relationship(
        "Friend",
        foreign_keys="Friend.friend_id",
        viewonly=True,
    )
    sent_friend_requests: Mapped[list["FriendRequest"]] = relationship(
        "FriendRequest",
        back_populates="from_user",
        cascade="all, delete-orphan",
        foreign_keys="FriendRequest.from_user_id",
    )
    received_friend_requests: Mapped[list["FriendRequest"]] = relationship(
        "FriendRequest",
        back_populates="to_user",
        cascade="all, delete-orphan",
        foreign_keys="FriendRequest.to_user_id",
    )
    sent_messages: Mapped[list["Message"]] = relationship(
        "Message",
        foreign_keys="Message.from_id",
        back_populates="sender",
    )
    received_messages: Mapped[list["Message"]] = relationship(
        "Message",
        foreign_keys="Message.to_id",
        back_populates="recipient",
    )
    signaling_outbox: Mapped[list["SignalingMessage"]] = relationship(
        "SignalingMessage",
        foreign_keys="SignalingMessage.from_user_id",
        back_populates="sender",
    )
    signaling_inbox: Mapped[list["SignalingMessage"]] = relationship(
        "SignalingMessage",
        foreign_keys="SignalingMessage.to_user_id",
        back_populates="recipient",
    )
    signed_pre_keys: Mapped[list["SignedPreKey"]] = relationship(
        "SignedPreKey",
        back_populates="user",
        cascade="all, delete-orphan",
        foreign_keys=lambda: [SignedPreKey.user_id],
        primaryjoin=lambda: User.id == SignedPreKey.user_id,
    )
    one_time_pre_keys: Mapped[list["OneTimePreKey"]] = relationship(
        "OneTimePreKey",
        back_populates="user",
        cascade="all, delete-orphan",
        foreign_keys=lambda: [OneTimePreKey.user_id],
        primaryjoin=lambda: User.id == OneTimePreKey.user_id,
    )
    security_events: Mapped[list["SecurityEvent"]] = relationship(
        "SecurityEvent",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    profile: Mapped["UserProfile | None"] = relationship(
        "UserProfile",
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )


class SignedPreKey(Base):
    __tablename__ = "signed_pre_keys"
    __table_args__ = (
        UniqueConstraint("user_id", "key_id", name="uq_signed_pre_keys_user_key_id"),
        Index("ix_signed_pre_keys_user_active", "user_id", "is_active"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    key_id: Mapped[int] = mapped_column(Integer)
    public_key: Mapped[str] = mapped_column(Text)
    signature: Mapped[str] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    rotated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    user: Mapped["User"] = relationship(
        "User",
        back_populates="signed_pre_keys",
        foreign_keys=lambda: [SignedPreKey.user_id],
        primaryjoin=lambda: SignedPreKey.user_id == User.id,
    )


class OneTimePreKey(Base):
    __tablename__ = "one_time_pre_keys"
    __table_args__ = (
        UniqueConstraint("user_id", "key_id", name="uq_one_time_pre_keys_user_key_id"),
        Index("ix_one_time_pre_keys_user_consumed", "user_id", "is_consumed"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    key_id: Mapped[int] = mapped_column(Integer)
    public_key: Mapped[str] = mapped_column(Text)
    is_consumed: Mapped[bool] = mapped_column(Boolean, default=False)
    consumed_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    user: Mapped["User"] = relationship(
        "User",
        foreign_keys=lambda: [OneTimePreKey.user_id],
        primaryjoin=lambda: OneTimePreKey.user_id == User.id,
        back_populates="one_time_pre_keys",
    )
    consumed_by_user: Mapped["User | None"] = relationship(
        "User",
        foreign_keys=lambda: [OneTimePreKey.consumed_by_user_id],
        primaryjoin=lambda: OneTimePreKey.consumed_by_user_id == User.id,
    )


class Friend(Base):
    __tablename__ = "friends"
    __table_args__ = (
        UniqueConstraint("user_id", "friend_id", name="uq_friends_user_friend"),
        Index("ix_friends_user_status", "user_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    friend_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(16), default="accepted")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id], back_populates="friends")
    friend_user: Mapped["User"] = relationship("User", foreign_keys=[friend_id])


class FriendRequest(Base):
    __tablename__ = "friend_requests"
    __table_args__ = (
        Index("ix_friend_requests_to_status", "to_user_id", "status"),
        Index("ix_friend_requests_from_status", "from_user_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    from_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    to_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(16), default="pending")
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    from_user: Mapped["User"] = relationship("User", foreign_keys=[from_user_id], back_populates="sent_friend_requests")
    to_user: Mapped["User"] = relationship("User", foreign_keys=[to_user_id], back_populates="received_friend_requests")


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        Index("ix_messages_to_delivered", "to_id", "delivered"),
        Index("ix_messages_sender_recipient_timestamp", "from_id", "to_id", "timestamp"),
        Index("ix_messages_recipient_sender_timestamp", "to_id", "from_id", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    from_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    to_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    encrypted_content: Mapped[str] = mapped_column(Text)
    message_type: Mapped[str] = mapped_column(String(32), default="text")
    status: Mapped[str] = mapped_column(String(16), default="sent")
    delivered: Mapped[bool] = mapped_column(Boolean, default=False)
    file_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    file_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    sender: Mapped["User"] = relationship("User", foreign_keys=[from_id], back_populates="sent_messages")
    recipient: Mapped["User"] = relationship("User", foreign_keys=[to_id], back_populates="received_messages")


class SignalingMessage(Base):
    __tablename__ = "signaling_messages"
    __table_args__ = (
        Index("ix_signaling_messages_to_handled", "to_user_id", "is_handled"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    from_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    to_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    msg_type: Mapped[str] = mapped_column(String(32))
    data: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    is_handled: Mapped[bool] = mapped_column(Boolean, default=False)

    sender: Mapped["User"] = relationship("User", foreign_keys=[from_user_id], back_populates="signaling_outbox")
    recipient: Mapped["User"] = relationship("User", foreign_keys=[to_user_id], back_populates="signaling_inbox")


class SecurityEvent(Base):
    __tablename__ = "security_events"
    __table_args__ = (
        Index("ix_security_events_user_timestamp", "user_id", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    event_type: Mapped[str] = mapped_column(String(64))
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    user: Mapped["User"] = relationship("User", back_populates="security_events")


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    birthday: Mapped[str | None] = mapped_column(String(32), nullable=True)
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gender: Mapped[str | None] = mapped_column(String(16), nullable=True)
    hobbies: Mapped[str | None] = mapped_column(Text, nullable=True)
    signature: Mapped[str | None] = mapped_column(Text, nullable=True)
    display_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    user: Mapped["User"] = relationship("User", back_populates="profile")
