"""Database connection: one SQLite engine and a session per request."""

from collections.abc import Iterator

from sqlalchemy import Engine, event
from sqlmodel import Session, SQLModel, create_engine

from app.core.config import settings


def turn_on_foreign_keys(connection, _record) -> None:
    """Turn foreign keys on for a new database connection.

    SQLite ignores foreign keys by default, so without this the database
    would accept broken links (for example a like on a post that does not exist).
    """
    connection.execute("PRAGMA foreign_keys=ON")


def make_engine(database_url: str) -> Engine:
    """Create a database engine that turns foreign keys on for every connection.

    The app uses one engine for sila.db; the tests use the same function
    to make a temporary database.
    """
    # check_same_thread=False lets FastAPI use the connection from its worker threads.
    new_engine = create_engine(database_url, connect_args={"check_same_thread": False})
    event.listen(new_engine, "connect", turn_on_foreign_keys)
    return new_engine


engine = make_engine(settings.database_url)


def create_tables(target_engine: Engine = engine) -> None:
    """Create every table defined with SQLModel(table=True), if it does not exist yet.

    Watch out: SQLModel only knows a table after its models.py has been imported.
    Each feature's router.py imports its own models, and main.py imports every
    router, so a new table appears as soon as its router is added to main.py.
    """
    SQLModel.metadata.create_all(target_engine)


def get_session() -> Iterator[Session]:
    """Give one database session to a request, and close it when the request ends.

    Endpoints receive it with: session: Session = Depends(get_session)
    """
    with Session(engine) as session:
        yield session
