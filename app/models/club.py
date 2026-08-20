from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, Enum as SqlEnum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class ClubMemberRole(str, Enum):
    OWNER = "OWNER"
    MEMBER = "MEMBER"


class Club(Base):
    __tablename__ = "clubs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    owner: Mapped["User"] = relationship(back_populates="owned_clubs")
    members: Mapped[list["ClubMember"]] = relationship(
        back_populates="club", cascade="all, delete-orphan", passive_deletes=True
    )
    activities: Mapped[list["ClubActivity"]] = relationship(
        back_populates="club", cascade="all, delete-orphan", passive_deletes=True
    )


class ClubMember(Base):
    __tablename__ = "club_members"

    club_id: Mapped[int] = mapped_column(
        ForeignKey("clubs.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[ClubMemberRole] = mapped_column(
        SqlEnum(ClubMemberRole, name="club_member_role"),
        default=ClubMemberRole.MEMBER,
        nullable=False,
    )
    joined_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)

    club: Mapped[Club] = relationship(back_populates="members")
    user: Mapped["User"] = relationship(back_populates="club_memberships")

