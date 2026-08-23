from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.core.security import hash_password
from app.db.database import SessionLocal
from app.models import (
    ActivityPriority,
    ActivityStatus,
    Club,
    ClubActivity,
    ClubMember,
    ClubMemberRole,
    User,
    UserRole,
)


def get_or_create_user(
    db,
    email: str,
    full_name: str,
    role: UserRole,
    legacy_email: str | None = None,
) -> User:
    user = db.scalar(select(User).where(User.email == email))
    if user is None and legacy_email is not None:
        user = db.scalar(select(User).where(User.email == legacy_email))
        if user is not None:
            user.email = email
    if user is None:
        user = User(
            email=email,
            full_name=full_name,
            role=role,
            password_hash=hash_password("ChangeMe123!"),
        )
        db.add(user)
        db.flush()
    return user


def seed() -> None:
    with SessionLocal() as db:
        admin = get_or_create_user(
            db,
            "admin@club.example.com",
            "Quản trị viên",
            UserRole.ADMIN,
            legacy_email="admin@club.local",
        )
        member = get_or_create_user(
            db,
            "member@club.example.com",
            "Thành viên mẫu",
            UserRole.USER,
            legacy_email="member@club.local",
        )

        club = db.scalar(select(Club).where(Club.name == "Câu lạc bộ Công nghệ"))
        if club is None:
            club = Club(
                name="Câu lạc bộ Công nghệ",
                description="Câu lạc bộ mẫu phục vụ kiểm thử và demo.",
                owner_id=admin.id,
            )
            db.add(club)
            db.flush()

        for user, role in ((admin, ClubMemberRole.OWNER), (member, ClubMemberRole.MEMBER)):
            membership = db.get(ClubMember, (club.id, user.id))
            if membership is None:
                db.add(ClubMember(club_id=club.id, user_id=user.id, role=role))

        activity = db.scalar(
            select(ClubActivity).where(
                ClubActivity.club_id == club.id,
                ClubActivity.title == "Tổ chức workshop FastAPI",
            )
        )
        if activity is None:
            db.add(
                ClubActivity(
                    club_id=club.id,
                    title="Tổ chức workshop FastAPI",
                    description="Chuẩn bị nội dung và địa điểm cho workshop.",
                    assignee_id=member.id,
                    status=ActivityStatus.TODO,
                    priority=ActivityPriority.HIGH,
                    due_date=datetime.now(UTC).replace(tzinfo=None) + timedelta(days=14),
                )
            )

        db.commit()
        print("Seed completed. Demo password: ChangeMe123!")


if __name__ == "__main__":
    seed()
