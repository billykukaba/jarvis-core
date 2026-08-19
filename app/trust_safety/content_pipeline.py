"""Content Safety Pipeline — text/image/video/audio ready seam."""

from __future__ import annotations

from typing import Any

from app.trust_safety.safety_analysis import SafetyAnalysisEngine


class ContentSafetyPipeline:
    def __init__(self) -> None:
        self._safety = SafetyAnalysisEngine()

    def run(
        self,
        *,
        text: str,
        media_type: str,
        media_hints: list[str],
    ) -> dict[str, Any]:
        base = self._safety.analyze(
            text=text,
            event_type="content",
            media_type=media_type,
            media_hints=media_hints,
            signals=[],
        )
        pipeline = ["ingest", "classify", "score", "recommend"]
        if media_type != "text":
            pipeline.insert(1, f"media_{media_type}_scan")
        return {
            **base,
            "message": f"Pipeline content safety ({media_type}) prêt.",
            "payloadHints": {
                "pipeline": pipeline,
                "mediaType": media_type,
                "readyFor": ["creator", "vision", "action"],
            },
        }
