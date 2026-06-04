from __future__ import annotations

from crisis_dispatch_system.models import DisasterScenario, IncidentSignal, LiveIncidentBundle, SourceStatus
from crisis_dispatch_system.rag import build_rag_query, ingest_live_bundle, retrieve_relevant_context


def _sample_bundle() -> LiveIncidentBundle:
    return LiveIncidentBundle(
        region="India",
        disaster_type="Flood",
        fetched_at="2026-06-04T12:00:00+00:00",
        incidents=[
            IncidentSignal(
                incident_id=1,
                source="google_news",
                incident_type="flood",
                location="Dehradun",
                summary="Flash flooding has blocked roads and rescue teams are being deployed.",
                severity="high",
                people_affected=120,
                medical_emergency=True,
                timestamp="2026-06-04T11:50:00+00:00",
                confidence=0.91,
                evidence_url="https://example.com/flood",
            ),
            IncidentSignal(
                incident_id=2,
                source="gdelt",
                incident_type="wildfire",
                location="California",
                summary="Wildfire smoke is spreading across the county.",
                severity="medium",
                people_affected=20,
                medical_emergency=False,
                timestamp="2026-06-04T11:40:00+00:00",
                confidence=0.65,
                evidence_url="https://example.com/fire",
            ),
        ],
        source_status=[
            SourceStatus(source="google_news", status="ok", count=1, note="Fetched one relevant article."),
        ],
        notes=["Live flood signals are concentrated around Dehradun."],
    )


def test_ingestion_and_retrieval_with_fallback_embeddings(monkeypatch, tmp_path):
    monkeypatch.setenv("RAG_STORE_PATH", str(tmp_path / "rag.sqlite3"))
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:9")

    scenario = DisasterScenario(disaster_type="Flood", region="India", report_count=5, search_terms="Dehradun")
    bundle = _sample_bundle()

    ingestion = ingest_live_bundle(scenario, bundle)
    assert ingestion["documents_indexed"] >= 3
    assert ingestion["chunks_indexed"] >= 3

    query = build_rag_query(
        scenario,
        {"location": "Dehradun", "incident_type": "flood", "severity": "high"},
    )
    retrieval = retrieve_relevant_context(query, region="India", disaster_type="Flood", limit=3)

    assert retrieval["matches"]
    top_match = retrieval["matches"][0]
    assert top_match["source"] == "google_news"
    assert "Dehradun" in top_match["content"]
    assert retrieval["embedding_backend"] == "hash-fallback"
