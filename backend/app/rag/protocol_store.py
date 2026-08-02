"""
CareMesh AI - Protocol retrieval abstraction (RAG-lite).

Loads safety/escalation protocol documents from data/protocols/*.json and
retrieves the best match for a given query using simple keyword overlap.
This keeps the MVP free of an external vector database while defining a
clean `ProtocolStore.retrieve()` interface that a real embeddings/vector
search backend (e.g. Pinecone) can implement identically later.

CareMesh AI never invents medical treatment advice: if no protocol
sufficiently matches the query, `retrieve()` returns a clear placeholder
rather than hallucinating instructions.
"""
from __future__ import annotations

import json
from pathlib import Path

from app.schemas.events import ProtocolResult

PROTOCOLS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "data" / "protocols"


class ProtocolStore:
    def __init__(self, protocols_dir: Path = PROTOCOLS_DIR) -> None:
        self.protocols_dir = protocols_dir
        self._docs: list[dict] = []
        self.load()

    def load(self) -> None:
        self._docs = []
        if not self.protocols_dir.exists():
            return
        for path in sorted(self.protocols_dir.glob("*.json")):
            try:
                with open(path, encoding="utf-8") as f:
                    self._docs.append(json.load(f))
            except (json.JSONDecodeError, OSError):
                continue

    def retrieve(self, query: str) -> ProtocolResult:
        query_lc = query.lower()
        best_doc = None
        best_score = 0

        for doc in self._docs:
            score = 0
            for kw in doc.get("keywords", []):
                if kw.lower() in query_lc:
                    score += 2
            if doc.get("protocol_id", "") in query_lc:
                score += 1
            if score > best_score:
                best_score = score
                best_doc = doc

        if best_doc is None:
            return ProtocolResult(
                protocol_id="unmatched",
                title="No matching safety protocol",
                steps=[
                    "No prototype protocol matched this event closely enough to retrieve safely.",
                    "Default action: notify caregiver for manual review rather than guess at a workflow.",
                ],
                source="CareMesh AI placeholder (no hallucinated medical instructions)",
                matched_query=query,
            )

        return ProtocolResult(
            protocol_id=best_doc["protocol_id"],
            title=best_doc["title"],
            steps=best_doc["steps"],
            source=best_doc.get("source", "data/protocols"),
            matched_query=query,
        )


protocol_store = ProtocolStore()
