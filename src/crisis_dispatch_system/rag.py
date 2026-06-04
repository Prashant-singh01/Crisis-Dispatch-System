from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from crisis_dispatch_system.models import DisasterScenario, LiveIncidentBundle


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _rag_store_path() -> Path:
    configured = os.getenv("RAG_STORE_PATH", "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    return _project_root() / "knowledge" / "rag_store.sqlite3"


def _connect() -> sqlite3.Connection:
    database_path = _rag_store_path()
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_rag_store() -> None:
    connection = _connect()
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS rag_chunks (
                chunk_id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                scenario_region TEXT NOT NULL,
                incident_location TEXT NOT NULL,
                disaster_type TEXT NOT NULL,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                evidence_url TEXT,
                incident_timestamp TEXT,
                fetched_at TEXT NOT NULL,
                embedding_backend TEXT NOT NULL,
                embedding_json TEXT NOT NULL,
                metadata_json TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_rag_chunks_region ON rag_chunks (scenario_region)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_rag_chunks_disaster ON rag_chunks (disaster_type)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_rag_chunks_fetched_at ON rag_chunks (fetched_at DESC)"
        )
        connection.commit()
    finally:
        connection.close()


def _normalize_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip())


def _normalize_scope(region: str) -> str:
    cleaned = _normalize_text(region)
    if not cleaned:
        return "Global"
    if cleaned.lower() in {"global", "world", "worldwide", "all", "any"}:
        return "Global"
    return cleaned


def _embedding_base_url() -> str:
    return (
        os.getenv("OLLAMA_BASE_URL")
        or os.getenv("API_BASE")
        or "http://localhost:11434"
    ).rstrip("/")


def _embedding_model() -> str:
    configured = os.getenv("OLLAMA_EMBED_MODEL", "").strip()
    if configured:
        return configured.removeprefix("ollama/")
    return "nomic-embed-text:latest"


def _chunk_text(text: str, *, chunk_size: int = 900, overlap: int = 120) -> list[str]:
    cleaned = _normalize_text(text)
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        if end < len(cleaned):
            split = cleaned.rfind(" ", start, end)
            if split > start + 120:
                end = split
        chunks.append(cleaned[start:end].strip())
        if end >= len(cleaned):
            break
        start = max(0, end - overlap)
    return [chunk for chunk in chunks if chunk]


def _fallback_embedding(text: str, dimensions: int = 128) -> list[float]:
    vector = [0.0] * dimensions
    tokens = re.findall(r"[a-z0-9]{2,}", text.lower())
    if not tokens:
        return vector

    for token in tokens:
        digest = hashlib.sha1(token.encode("utf-8")).digest()
        bucket = int.from_bytes(digest[:2], "big") % dimensions
        sign = 1.0 if digest[2] % 2 == 0 else -1.0
        weight = 1.0 + ((digest[3] % 7) / 10.0)
        vector[bucket] += sign * weight
    return _normalize_vector(vector)


def _normalize_vector(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [value / norm for value in vector]


def _embed_with_ollama(texts: list[str]) -> tuple[list[list[float]], str]:
    model = _embedding_model()
    response = requests.post(
        f"{_embedding_base_url()}/api/embed",
        json={"model": model, "input": texts},
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    embeddings = payload.get("embeddings")
    if isinstance(embeddings, list) and embeddings:
        normalized = [_normalize_vector([float(value) for value in embedding]) for embedding in embeddings]
        return normalized, f"ollama:{model}"

    if "embedding" in payload:
        single = _normalize_vector([float(value) for value in payload["embedding"]])
        return [single], f"ollama:{model}"

    raise ValueError("Ollama embedding response did not include embeddings")


def embed_texts(texts: list[str]) -> tuple[list[list[float]], str]:
    if not texts:
        return [], "none"
    try:
        return _embed_with_ollama(texts)
    except Exception:
        return ([_fallback_embedding(text) for text in texts], "hash-fallback")


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    return float(sum(l_value * r_value for l_value, r_value in zip(left, right)))


def _incident_document(
    scenario: DisasterScenario,
    bundle: LiveIncidentBundle,
    incident: Any,
) -> dict[str, Any]:
    title = f"{incident.source.upper()} incident in {incident.location}"
    content = (
        f"Scenario region: {scenario.region or 'Global'}. "
        f"Disaster type: {scenario.disaster_type}. "
        f"Incident location: {incident.location}. "
        f"Incident type: {incident.incident_type}. "
        f"Severity: {incident.severity}. "
        f"Confidence: {incident.confidence}. "
        f"People affected: {incident.people_affected}. "
        f"Medical emergency: {incident.medical_emergency}. "
        f"Observed at: {incident.timestamp}. "
        f"Summary: {incident.summary}. "
        f"Evidence URL: {incident.evidence_url or 'N/A'}."
    )
    document_key = (
        f"incident:{scenario.region}:{scenario.disaster_type}:{incident.incident_id}:"
        f"{incident.timestamp}:{incident.source}"
    )
    return {
        "document_id": hashlib.sha1(document_key.encode("utf-8")).hexdigest(),
        "scenario_region": _normalize_scope(scenario.region),
        "incident_location": _normalize_text(incident.location) or "Unknown",
        "disaster_type": _normalize_text(scenario.disaster_type) or "incident",
        "source": incident.source,
        "title": title,
        "content": content,
        "evidence_url": incident.evidence_url,
        "incident_timestamp": incident.timestamp,
        "fetched_at": bundle.fetched_at,
        "metadata": {
            "incident_id": incident.incident_id,
            "severity": incident.severity,
            "confidence": incident.confidence,
            "medical_emergency": incident.medical_emergency,
            "people_affected": incident.people_affected,
            "latitude": incident.latitude,
            "longitude": incident.longitude,
            "summary": incident.summary,
        },
    }


def _status_document(
    scenario: DisasterScenario,
    bundle: LiveIncidentBundle,
    status: Any,
) -> dict[str, Any]:
    title = f"{status.source.upper()} source status"
    content = (
        f"Scenario region: {scenario.region or 'Global'}. "
        f"Disaster type: {scenario.disaster_type}. "
        f"Source: {status.source}. "
        f"Status: {status.status}. "
        f"Result count: {status.count}. "
        f"Note: {status.note}."
    )
    document_key = (
        f"status:{scenario.region}:{scenario.disaster_type}:{status.source}:{bundle.fetched_at}"
    )
    return {
        "document_id": hashlib.sha1(document_key.encode("utf-8")).hexdigest(),
        "scenario_region": _normalize_scope(scenario.region),
        "incident_location": _normalize_scope(scenario.region),
        "disaster_type": _normalize_text(scenario.disaster_type) or "incident",
        "source": status.source,
        "title": title,
        "content": content,
        "evidence_url": None,
        "incident_timestamp": bundle.fetched_at,
        "fetched_at": bundle.fetched_at,
        "metadata": {
            "status": status.status,
            "count": status.count,
            "note": status.note,
        },
    }


def _bundle_note_document(
    scenario: DisasterScenario,
    bundle: LiveIncidentBundle,
    note: str,
    index: int,
) -> dict[str, Any]:
    title = f"Bundle note {index + 1}"
    content = (
        f"Scenario region: {scenario.region or 'Global'}. "
        f"Disaster type: {scenario.disaster_type}. "
        f"Fetched at: {bundle.fetched_at}. "
        f"Operational note: {note}."
    )
    document_key = f"note:{scenario.region}:{scenario.disaster_type}:{bundle.fetched_at}:{index}"
    return {
        "document_id": hashlib.sha1(document_key.encode("utf-8")).hexdigest(),
        "scenario_region": _normalize_scope(scenario.region),
        "incident_location": _normalize_scope(scenario.region),
        "disaster_type": _normalize_text(scenario.disaster_type) or "incident",
        "source": "system_note",
        "title": title,
        "content": content,
        "evidence_url": None,
        "incident_timestamp": bundle.fetched_at,
        "fetched_at": bundle.fetched_at,
        "metadata": {"note": note},
    }


def _build_documents(
    scenario: DisasterScenario,
    bundle: LiveIncidentBundle,
) -> list[dict[str, Any]]:
    documents = [
        _incident_document(scenario, bundle, incident)
        for incident in bundle.incidents
    ]
    documents.extend(
        _status_document(scenario, bundle, status)
        for status in bundle.source_status
    )
    documents.extend(
        _bundle_note_document(scenario, bundle, note, index)
        for index, note in enumerate(bundle.notes)
    )
    return documents


def ingest_live_bundle(
    scenario: DisasterScenario,
    bundle: LiveIncidentBundle,
) -> dict[str, Any]:
    initialize_rag_store()
    documents = _build_documents(scenario, bundle)
    chunk_rows: list[dict[str, Any]] = []

    for document in documents:
        for chunk_index, chunk in enumerate(_chunk_text(document["content"])):
            chunk_key = f"{document['document_id']}:{chunk_index}:{chunk}"
            chunk_rows.append(
                {
                    **document,
                    "chunk_id": hashlib.sha1(chunk_key.encode("utf-8")).hexdigest(),
                    "chunk_index": chunk_index,
                    "content": chunk,
                }
            )

    embeddings, backend = embed_texts([row["content"] for row in chunk_rows])

    connection = _connect()
    try:
        for row, embedding in zip(chunk_rows, embeddings):
            connection.execute(
                """
                INSERT INTO rag_chunks (
                    chunk_id, document_id, chunk_index, scenario_region, incident_location,
                    disaster_type, source, title, content, evidence_url, incident_timestamp,
                    fetched_at, embedding_backend, embedding_json, metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(chunk_id) DO UPDATE SET
                    content = excluded.content,
                    evidence_url = excluded.evidence_url,
                    incident_timestamp = excluded.incident_timestamp,
                    fetched_at = excluded.fetched_at,
                    embedding_backend = excluded.embedding_backend,
                    embedding_json = excluded.embedding_json,
                    metadata_json = excluded.metadata_json
                """,
                (
                    row["chunk_id"],
                    row["document_id"],
                    row["chunk_index"],
                    row["scenario_region"],
                    row["incident_location"],
                    row["disaster_type"],
                    row["source"],
                    row["title"],
                    row["content"],
                    row["evidence_url"],
                    row["incident_timestamp"],
                    row["fetched_at"],
                    backend,
                    json.dumps(embedding),
                    json.dumps(row["metadata"]),
                ),
            )
        connection.commit()
    finally:
        connection.close()

    return {
        "documents_indexed": len(documents),
        "chunks_indexed": len(chunk_rows),
        "embedding_backend": backend,
        "store_path": str(_rag_store_path()),
    }


def build_rag_query(
    scenario: DisasterScenario,
    selected_crisis: dict[str, Any] | None = None,
) -> str:
    selected_crisis = selected_crisis or {}
    return _normalize_text(
        " ".join(
            [
                f"Find the most relevant live crisis evidence for region {scenario.region or 'Global'}.",
                f"Disaster type: {scenario.disaster_type}.",
                f"Search terms: {scenario.search_terms or 'none'}.",
                f"Priority location: {selected_crisis.get('location') or 'unknown'}.",
                f"Priority incident type: {selected_crisis.get('incident_type') or scenario.disaster_type}.",
                f"Priority severity: {selected_crisis.get('severity') or 'unknown'}.",
            ]
        )
    )


def retrieve_relevant_context(
    query_text: str,
    *,
    region: str = "",
    disaster_type: str = "",
    limit: int = 6,
) -> dict[str, Any]:
    initialize_rag_store()
    query_embeddings, backend = embed_texts([query_text])
    query_embedding = query_embeddings[0] if query_embeddings else []

    normalized_region = _normalize_scope(region)
    normalized_disaster = _normalize_text(disaster_type).lower()
    rows: list[sqlite3.Row]

    connection = _connect()
    try:
        rows = connection.execute(
            """
            SELECT chunk_id, scenario_region, incident_location, disaster_type, source, title,
                   content, evidence_url, incident_timestamp, fetched_at, embedding_backend,
                   embedding_json, metadata_json
            FROM rag_chunks
            ORDER BY fetched_at DESC
            LIMIT 500
            """
        ).fetchall()
    finally:
        connection.close()

    scored_results: list[dict[str, Any]] = []
    for row in rows:
        row_region = _normalize_scope(row["scenario_region"])
        row_disaster = _normalize_text(row["disaster_type"]).lower()
        if normalized_region != "Global" and row_region not in {normalized_region, "Global"}:
            continue
        if normalized_disaster and row_disaster and row_disaster != normalized_disaster:
            continue

        embedding = json.loads(row["embedding_json"])
        score = _cosine_similarity(query_embedding, embedding)
        metadata = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
        scored_results.append(
            {
                "chunk_id": row["chunk_id"],
                "source": row["source"],
                "title": row["title"],
                "content": row["content"],
                "scenario_region": row_region,
                "incident_location": row["incident_location"],
                "disaster_type": row["disaster_type"],
                "evidence_url": row["evidence_url"],
                "incident_timestamp": row["incident_timestamp"],
                "fetched_at": row["fetched_at"],
                "score": round(score, 4),
                "metadata": metadata,
            }
        )

    scored_results.sort(
        key=lambda item: (
            item["score"],
            item["metadata"].get("medical_emergency", False),
            item["metadata"].get("people_affected", 0),
            item["fetched_at"],
        ),
        reverse=True,
    )

    return {
        "query": query_text,
        "embedding_backend": backend,
        "matches": scored_results[:limit],
    }
