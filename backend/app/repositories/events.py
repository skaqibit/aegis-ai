"""SQLAlchemy Core, one short SQLite transaction per operation."""
from contextlib import contextmanager
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Iterator

from sqlalchemy import (
    JSON, Column, ColumnElement, Connection, Float, Integer, MetaData, String, Table, URL,
    create_engine, delete, func, insert, or_, select, tuple_,
)
from sqlalchemy.exc import SQLAlchemyError

from backend.app.core.firewall import Decision, FirewallVerdict, Risk, SecurityEvent, Status
from backend.app.schemas import Analytics, CountedEventsPage, Event, EventsPage, Latency, PageQuery

events = Table(
    "events", MetaData(),
    Column("event_id", String, primary_key=True),
    Column("timestamp", String, nullable=False, index=True),
    Column("direction", String, nullable=False),
    Column("decision", String, nullable=False),
    Column("risk", String, nullable=False),
    Column("detector_status", String, nullable=False),
    Column("heuristic_status", String, nullable=False),
    Column("reason_codes", JSON, nullable=False),
    Column("signal_categories", JSON, nullable=False),
    Column("model_version", String, nullable=False),
    Column("engine_version", String, nullable=False),
    Column("policy_version", Integer, nullable=False),
    Column("input_length", Integer, nullable=False),
    Column("latency_ms", Float, nullable=False),
)
newest = select(events).order_by(events.c.timestamp.desc(), events.c.event_id.desc())


def _filters(query: PageQuery) -> Iterator[ColumnElement[bool]]:
    if query.decision:
        yield events.c.decision == query.decision
    if query.risk:
        yield events.c.risk == query.risk
    if query.start:
        yield events.c.timestamp >= query.start
    if query.end:
        yield events.c.timestamp < query.end
    if query.q:
        columns = (events.c.event_id, events.c.model_version, events.c.engine_version)
        yield or_(*(func.instr(func.lower(column), query.q.lower()) > 0 for column in columns))


class StorageUnavailable(Exception):
    pass


class InvalidCursor(Exception):
    pass


class EventStore:
    def __init__(self, path: Path, days: int):
        self.engine = create_engine(
            URL.create("sqlite", database=str(path)), hide_parameters=True,
            connect_args={"timeout": 2, "check_same_thread": False},
        )
        self.retention = timedelta(days=days)

    @contextmanager
    def transaction(self, *, initialize: bool = False) -> Iterator[Connection]:
        try:
            with self.engine.begin() as db:
                if initialize:
                    events.create(db, checkfirst=True)
                cutoff = (datetime.now(UTC) - self.retention).isoformat(timespec="microseconds")
                db.execute(delete(events).where(events.c.timestamp < cutoff))
                yield db
        except (SQLAlchemyError, ValueError):
            raise StorageUnavailable from None

    def start(self) -> None:
        with self.transaction(initialize=True) as db:
            db.execute(select(events).limit(0))

    def close(self) -> None:
        self.engine.dispose()

    @staticmethod
    def project(verdict: FirewallVerdict) -> Event:
        safe = SecurityEvent.from_result(verdict)
        return Event(**asdict(safe), model_version=verdict.ml.model_version)

    def save(self, verdict: FirewallVerdict) -> Event:
        event = self.project(verdict)
        with self.transaction() as db:
            db.execute(insert(events), event.model_dump(mode="json"))
        return event

    def page(self, query: PageQuery) -> CountedEventsPage | EventsPage:
        with self.transaction() as db:
            filters = list(_filters(query))
            statement = newest.where(*filters)
            count = select(func.count()).select_from(events)
            preceding = 0
            if query.cursor:
                stamp = db.scalar(select(events.c.timestamp).where(*filters, events.c.event_id == query.cursor))
                if stamp is None:
                    raise InvalidCursor
                key = tuple_(events.c.timestamp, events.c.event_id)
                anchor = (stamp, query.cursor)
                statement = statement.where(key < anchor)
                if query.include_counts == "true":
                    preceding = db.execute(count.where(*filters, key >= anchor)).scalar_one()
            items = [Event.model_validate(row) for row in
                     db.execute(statement.limit(query.limit + 1)).mappings()]
            page = items[:query.limit]
            cursor = page[-1].event_id if len(items) > query.limit else None
            if query.include_counts == "true":
                total = db.execute(count).scalar_one()
                matching = db.execute(count.where(*filters)).scalar_one() if filters else total
                return CountedEventsPage(items=page, next_cursor=cursor, total_retained=total,
                                         total_matching=matching, preceding=preceding)
            return EventsPage(items=page, next_cursor=cursor)

    def analytics(self) -> Analytics:
        with self.transaction() as db:
            def distribution[T: (Decision, Risk, Status)](column: Column, values: type[T]) -> dict[T, int]:
                counts = dict(db.execute(select(column, func.count()).group_by(column)).all())
                return {item: counts.get(item, 0) for item in values}

            latency = events.c.latency_ms
            total, low, mean, high = db.execute(select(
                func.count(), func.min(latency), func.avg(latency), func.max(latency)
            )).one()
            return Analytics(
                total_scans=total,
                decisions=distribution(events.c.decision, Decision),
                risk_distribution=distribution(events.c.risk, Risk),
                detector_status_distribution=distribution(events.c.detector_status, Status),
                latency=Latency(min_ms=low, mean_ms=mean, max_ms=high),
                recent_activity=[Event.model_validate(row) for row in
                                 db.execute(newest.limit(10)).mappings()],
            )
