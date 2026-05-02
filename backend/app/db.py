from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from peewee import SqliteDatabase

from app.config import get_settings

_settings = get_settings()
_path = Path(_settings.database_url.replace("sqlite:///", "", 1))
_path.parent.mkdir(parents=True, exist_ok=True)

db = SqliteDatabase(
    str(_path),
    pragmas={"foreign_keys": 1},
    check_same_thread=False,
)


@contextmanager
def db_transaction() -> Generator[None, None, None]:
    with db.atomic():
        yield


def get_db() -> Generator[None, None, None]:
    if db.is_closed():
        db.connect(reuse_if_open=True)
    with db.atomic():
        yield
