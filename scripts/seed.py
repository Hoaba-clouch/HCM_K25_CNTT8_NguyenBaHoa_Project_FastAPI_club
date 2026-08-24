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
    else:
        user.full_name = full_name
        user.role = role
        user.is_active = True
        user.password_hash = hash_password("ChangeMe123!")
    return user


def get_or_create_club(db, name: str, description: str, owner: User) -> Club:
    club = db.scalar(select(Club).where(Club.name == name))
    if club is None:
        club = Club(name=name, description=description, owner_id=owner.id)
        db.add(club)
        db.flush()
    else:
        club.description = description
        club.owner_id = owner.id
        club.is_deleted = False
        club.deleted_at = None
    return club


def ensure_membership(db, club: Club, user: User, role: ClubMemberRole) -> None:
    membership = db.get(ClubMember, (club.id, user.id))
    if membership is None:
        db.add(ClubMember(club_id=club.id, user_id=user.id, role=role))
    else:
        membership.role = role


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
        an = get_or_create_user(db, "an@club.example.com", "Nguyễn Văn An", UserRole.USER)
        binh = get_or_create_user(db, "binh@club.example.com", "Trần Gia Bình", UserRole.USER)
        chi = get_or_create_user(db, "chi@club.example.com", "Lê Minh Chi", UserRole.USER)
        dung = get_or_create_user(db, "dung@club.example.com", "Phạm Hoàng Dũng", UserRole.USER)

        technology_club = get_or_create_club(
            db,
            "Câu lạc bộ Công nghệ",
            "Nghiên cứu lập trình, phần mềm và tổ chức workshop công nghệ.",
            admin,
        )
        music_club = get_or_create_club(
            db,
            "Câu lạc bộ Âm nhạc",
            "Sinh hoạt văn nghệ, luyện tập và tổ chức chương trình âm nhạc.",
            member,
        )
        sports_club = get_or_create_club(
            db,
            "Câu lạc bộ Thể thao",
            "Tổ chức hoạt động bóng đá, cầu lông và rèn luyện sức khỏe.",
            an,
        )
        volunteer_club = get_or_create_club(
            db,
            "Câu lạc bộ Tình nguyện",
            "Tổ chức hoạt động cộng đồng và hỗ trợ sinh viên.",
            binh,
        )

        memberships = (
            (technology_club, admin, ClubMemberRole.OWNER),
            (technology_club, member, ClubMemberRole.MEMBER),
            (technology_club, an, ClubMemberRole.MEMBER),
            (music_club, member, ClubMemberRole.OWNER),
            (music_club, binh, ClubMemberRole.MEMBER),
            (music_club, chi, ClubMemberRole.MEMBER),
            (sports_club, an, ClubMemberRole.OWNER),
            (sports_club, admin, ClubMemberRole.MEMBER),
            (sports_club, dung, ClubMemberRole.MEMBER),
            (volunteer_club, binh, ClubMemberRole.OWNER),
            (volunteer_club, member, ClubMemberRole.MEMBER),
            (volunteer_club, chi, ClubMemberRole.MEMBER),
        )
        for club, user, role in memberships:
            ensure_membership(db, club, user, role)

        activity = db.scalar(
            select(ClubActivity).where(
                ClubActivity.club_id == technology_club.id,
                ClubActivity.title == "Tổ chức workshop FastAPI",
            )
        )
        if activity is None:
            db.add(
                ClubActivity(
                    club_id=technology_club.id,
                    title="Tổ chức workshop FastAPI",
                    description="Chuẩn bị nội dung và địa điểm cho workshop.",
                    assignee_id=member.id,
                    status=ActivityStatus.TODO,
                    priority=ActivityPriority.HIGH,
                    due_date=datetime.now(UTC).replace(tzinfo=None) + timedelta(days=14),
                )
            )

        db.commit()
        print("Seed completed: 6 users, 4 clubs. Demo password: ChangeMe123!")


if __name__ == "__main__":
    seed()
