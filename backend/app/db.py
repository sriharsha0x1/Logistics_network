from contextlib import contextmanager
from typing import Any, Generator

from neo4j import Driver, GraphDatabase, Session
from neo4j.exceptions import ServiceUnavailable, AuthError

from app.config import settings

_driver: Driver | None = None


def get_driver() -> Driver:
    global _driver
    if _driver is None:
        if not settings.cognodb_uri or not settings.cognodb_password:
            raise RuntimeError("CognoDB credentials are not configured")
        _driver = GraphDatabase.driver(
            settings.cognodb_uri,
            auth=(settings.cognodb_username, settings.cognodb_password),
        )
    return _driver


def close_driver() -> None:
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None


def check_connectivity() -> dict[str, Any]:
    try:
        driver = get_driver()
        driver.verify_connectivity()
        with driver.session() as session:
            result = session.run("RETURN 1 AS ok")
            record = result.single()
            return {"connected": True, "ok": record["ok"] if record else None}
    except (ServiceUnavailable, AuthError, RuntimeError) as exc:
        return {"connected": False, "error": str(exc)}
    except Exception as exc:
        return {"connected": False, "error": f"Unexpected database error: {exc}"}


@contextmanager
def get_session() -> Generator[Session, None, None]:
    driver = get_driver()
    session = driver.session()
    try:
        yield session
    finally:
        session.close()


def run_query(query: str, parameters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    with get_session() as session:
        result = session.run(query, parameters or {})
        return [dict(record) for record in result]
