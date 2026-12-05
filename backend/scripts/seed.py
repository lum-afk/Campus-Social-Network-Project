"""Fill an empty database with fictional demonstration data.

Run from the backend folder:  uv run python -m scripts.seed
It only runs on an empty database. To start again, delete backend/sila.db first.

Everything is created through the models, so the data follows the same rules as the
app: passwords are stored only as bcrypt hashes, and rich text is cleaned.
The app has no endpoint that grants roles, so the moderators, the admin and the second
organizer exist only here. All people and content are fictional.
"""

from sqlmodel import Session, select

from app.auth.models import GlobalRole, User
from app.communities.models import (
    Community,
    CommunityRole,
    Membership,
    MembershipStatus,
    OfficialRequest,
    Visibility,
)
from app.core.database import create_tables, engine
from app.core.sanitize import clean_html
from app.core.security import hash_password
from app.drafts.models import Draft
from app.moderation.models import Report
from app.posts.models import Audience, Comment, Like, Post

# One shared password for every demo account. Fictional data only; never use it elsewhere.
DEMO_PASSWORD = "SilaDemo2026"

# (key, display name, global role)
PEOPLE = [
    ("amal", "Amal", GlobalRole.STUDENT),  # organizer of Robotics Club
    ("bilal", "Bilal", GlobalRole.STUDENT),  # second organizer of Robotics Club
    ("chen", "Chen", GlobalRole.STUDENT),  # member of Robotics Club, waiting for Chess Society
    ("dana", "Dana", GlobalRole.STUDENT),  # organizer of Chess Society and Debate Club
    ("mona", "Mona", GlobalRole.MODERATOR),
    ("majid", "Majid", GlobalRole.MODERATOR),  # second moderator, for independent appeal reviews
    ("ada", "Ada", GlobalRole.ADMIN),
]


def email_of(key: str) -> str:
    """The demo account's email address, on the default allowed university domain."""
    return f"{key}@university.example"


def add_user(session: Session, key: str, name: str, role: GlobalRole) -> User:
    """Create a verified demo user with the shared demo password."""
    user = User(
        email=email_of(key),
        display_name=name,
        password_hash=hash_password(DEMO_PASSWORD),
        is_verified=True,
        global_role=role,
    )
    session.add(user)
    return user


def add_member(session, user, community, role=CommunityRole.MEMBER, approved=True) -> None:
    """Add a membership: an organizer or member, approved or still waiting."""
    status = MembershipStatus.APPROVED if approved else MembershipStatus.PENDING
    session.add(Membership(user_id=user.id, community_id=community.id, role=role, status=status))


def add_post(session, author, body, audience=Audience.UNIVERSITY, community=None) -> Post:
    """Create a published post with cleaned rich text."""
    post = Post(
        author_id=author.id,
        community_id=community.id if community else None,
        body=clean_html(body),
        audience=audience,
    )
    session.add(post)
    session.flush()  # give the post its id now, so comments and likes can point to it
    return post


def seed(session: Session) -> dict[str, User]:
    """Create the demo data in an empty database and return the users by key.

    Raises RuntimeError if the database already has users, so existing data is never mixed
    with demo data.
    """
    if session.exec(select(User)).first() is not None:
        raise RuntimeError("The database already has data. Delete backend/sila.db and run again.")

    users = {key: add_user(session, key, name, role) for key, name, role in PEOPLE}
    session.flush()  # give every user an id

    robotics = Community(
        name="Robotics Club",
        description="We build robots and compete in the spring fair.",
        visibility=Visibility.OPEN,
        is_official=True,
        creator_id=users["amal"].id,
    )
    chess = Community(
        name="Chess Society",
        description="Weekly games. New members are approved by an organizer.",
        visibility=Visibility.RESTRICTED,
        creator_id=users["dana"].id,
    )
    debate = Community(
        name="Debate Club",
        description="Practice debates every Wednesday.",
        visibility=Visibility.OPEN,
        creator_id=users["dana"].id,
    )
    session.add_all([robotics, chess, debate])
    session.flush()

    add_member(session, users["amal"], robotics, CommunityRole.ORGANIZER)
    add_member(session, users["bilal"], robotics, CommunityRole.ORGANIZER)
    add_member(session, users["chen"], robotics)
    add_member(session, users["dana"], chess, CommunityRole.ORGANIZER)
    add_member(session, users["amal"], chess)
    add_member(session, users["chen"], chess, approved=False)  # waits for Dana's approval
    add_member(session, users["dana"], debate, CommunityRole.ORGANIZER)

    # Debate Club asks for official status; Ada (admin) can decide it in the demo.
    session.add(
        OfficialRequest(
            community_id=debate.id,
            requester_id=users["dana"].id,
            reason="We run weekly debates for over 40 students.",
        )
    )

    welcome = add_post(
        session,
        users["amal"],
        "<h2>Welcome to Sila!</h2><p>Robotics Club meets every <strong>Thursday</strong>. "
        'Read our <a href="https://robotics.university.example">club page</a>.</p>',
    )
    add_post(
        session,
        users["dana"],
        "<p>Chess Society members: the tournament draw is on <em>Monday</em>.</p>",
        audience=Audience.COMMUNITY,
        community=chess,
    )
    rude = add_post(
        session, users["chen"], "<p>This club is the worst, everyone there is useless.</p>"
    )

    session.add_all(
        [
            Comment(post_id=welcome.id, author_id=users["bilal"].id, body="See you on Thursday!"),
            Comment(post_id=welcome.id, author_id=users["chen"].id, body="Can beginners join?"),
            Comment(
                post_id=welcome.id, author_id=users["amal"].id, body="Yes, everyone is welcome."
            ),
            Like(user_id=users["bilal"].id, post_id=welcome.id),
            Like(user_id=users["chen"].id, post_id=welcome.id),
        ]
    )

    # A pending report, so a moderator has something to review in the demo.
    session.add(Report(reporter_id=users["dana"].id, post_id=rude.id, reason="Insulting language"))

    # A shared draft for the live collaboration demo (Amal and Bilal are both organizers).
    session.add(
        Draft(
            community_id=robotics.id,
            owner_id=users["amal"].id,
            title="Spring robotics fair",
            body=clean_html("<h2>Spring robotics fair</h2><p>Date and place to be confirmed.</p>"),
        )
    )

    session.commit()
    return users


def main() -> None:
    """Create the tables if needed, add the demo data and print the demo accounts."""
    create_tables()
    with Session(engine) as session:
        try:
            seed(session)
        except RuntimeError as error:
            print(error)
            return
    print("Demo data loaded. Every account uses the password:", DEMO_PASSWORD)
    for key, name, role in PEOPLE:
        print(f"  {email_of(key):28} {name:6} {role.value}")


if __name__ == "__main__":
    main()
