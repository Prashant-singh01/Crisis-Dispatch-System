from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

import psycopg

from crisis_dispatch_system.models import DisasterScenario, LiveIncidentBundle


def _database_url() -> str | None:
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return database_url

    host = os.getenv("POSTGRES_HOST")
    if not host:
        return None

    user = os.getenv("POSTGRES_USER", "postgres")
    password = os.getenv("POSTGRES_PASSWORD", "postgres")
    database = os.getenv("POSTGRES_DB", "crisis_dispatch")
    port = os.getenv("POSTGRES_PORT", "5432")
    return f"postgresql://{user}:{password}@{host}:{port}/{database}"


def _connect() -> psycopg.Connection | None:
    database_url = _database_url()
    if not database_url:
        return None

    try:
        return psycopg.connect(database_url, autocommit=True)
    except Exception:
        return None


def initialize_storage() -> None:
    connection = _connect()
    if connection is None:
        return

    with connection.cursor() as cursor:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS dispatch_runs (
                run_id text PRIMARY KEY,
                created_at timestamptz NOT NULL,
                scenario jsonb NOT NULL,
                scout_report jsonb NOT NULL,
                verification_report jsonb NOT NULL,
                dispatch_plan jsonb NOT NULL
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS live_incident_snapshots (
                snapshot_id text PRIMARY KEY,
                created_at timestamptz NOT NULL,
                scenario jsonb NOT NULL,
                incident_bundle jsonb NOT NULL
            )
            """
        )


def save_dispatch_run(
    run_id: str,
    scenario: DisasterScenario,
    scout_report: Any,
    verification_report: Any,
    dispatch_plan: Any,
) -> None:
    connection = _connect()
    if connection is None:
        return

    initialize_storage()
    payload = (
        run_id,
        datetime.now(timezone.utc),
        json.dumps(scenario.model_dump()),
        json.dumps(scout_report),
        json.dumps(verification_report),
        json.dumps(dispatch_plan),
    )

    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO dispatch_runs (
                run_id, created_at, scenario, scout_report,
                verification_report, dispatch_plan
            )
            VALUES (%s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb)
            ON CONFLICT (run_id) DO UPDATE SET
                created_at = EXCLUDED.created_at,
                scenario = EXCLUDED.scenario,
                scout_report = EXCLUDED.scout_report,
                verification_report = EXCLUDED.verification_report,
                dispatch_plan = EXCLUDED.dispatch_plan
            """,
            payload,
        )


def save_live_incident_snapshot(
    snapshot_id: str,
    scenario: DisasterScenario,
    bundle: LiveIncidentBundle,
) -> None:
    connection = _connect()
    if connection is None:
        return

    initialize_storage()
    payload = (
        snapshot_id,
        datetime.now(timezone.utc),
        json.dumps(scenario.model_dump()),
        json.dumps(bundle.model_dump()),
    )

    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO live_incident_snapshots (
                snapshot_id, created_at, scenario, incident_bundle
            )
            VALUES (%s, %s, %s::jsonb, %s::jsonb)
            ON CONFLICT (snapshot_id) DO UPDATE SET
                created_at = EXCLUDED.created_at,
                scenario = EXCLUDED.scenario,
                incident_bundle = EXCLUDED.incident_bundle
            """,
            payload,
        )


def load_recent_dispatch_runs(limit: int = 10) -> list[dict[str, Any]]:
    connection = _connect()
    if connection is None:
        return []

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT run_id, created_at, scenario, scout_report,
                   verification_report, dispatch_plan
            FROM dispatch_runs
            ORDER BY created_at DESC
            LIMIT %s
            """,
            (limit,),
        )
        rows = cursor.fetchall()

    return [
        {
            "run_id": row[0],
            "created_at": row[1].isoformat() if row[1] else None,
            "scenario": row[2],
            "scout_report": row[3],
            "verification_report": row[4],
            "dispatch_plan": row[5],
        }
        for row in rows
    ]


def load_recent_live_snapshots(limit: int = 10) -> list[dict[str, Any]]:
    connection = _connect()
    if connection is None:
        return []

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT snapshot_id, created_at, scenario, incident_bundle
            FROM live_incident_snapshots
            ORDER BY created_at DESC
            LIMIT %s
            """,
            (limit,),
        )
        rows = cursor.fetchall()

    return [
        {
            "snapshot_id": row[0],
            "created_at": row[1].isoformat() if row[1] else None,
            "scenario": row[2],
            "incident_bundle": row[3],
        }
        for row in rows
    ]
