"""Tests Content Preview (Tendances Aperçu IA)."""

from __future__ import annotations

import unittest

from app.content_preview import (
    ContentFollowUpRequest,
    ContentInsightRequest,
    ContentPreviewEngine,
)


class ContentPreviewEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = ContentPreviewEngine()

    def test_analyze_summary_and_origin(self) -> None:
        result = self.engine.analyze(
            ContentInsightRequest(
                publication_id="tp1",
                content_type="photo",
                caption="Concert au soleil",
                author_name="SkyRift",
                author_id="skyrift",
            )
        )
        self.assertIn("photo", result.summary.lower())
        self.assertIn("Concert", result.summary)
        self.assertEqual(result.source_context, "Origine non déterminée")
        self.assertTrue(result.conversation_context_id)
        self.assertTrue(any("métadonnées" in u or "pixel" in u for u in result.uncertainty) or result.uncertainty)

    def test_follow_up_author(self) -> None:
        result = self.engine.analyze(
            ContentInsightRequest(
                publication_id="tp2",
                content_type="video",
                caption="Clip Flow",
                author_name="Neville",
            )
        )
        follow = self.engine.follow_up(
            ContentFollowUpRequest(
                conversation_context_id=result.conversation_context_id,
                question="Qui est l'auteur ?",
            )
        )
        self.assertIn("Neville", follow.answer)
        self.assertTrue(follow.used_context)

    def test_follow_up_source_honest(self) -> None:
        result = self.engine.analyze(
            ContentInsightRequest(
                publication_id="tp3",
                content_type="fuwrite",
                caption="Texte seul",
                author_name="OceanRae",
            )
        )
        follow = self.engine.follow_up(
            ContentFollowUpRequest(
                conversation_context_id=result.conversation_context_id,
                question="Quelle est l'origine ?",
            )
        )
        self.assertIn("origine", follow.answer.lower())

    def test_missing_context(self) -> None:
        follow = self.engine.follow_up(
            ContentFollowUpRequest(
                conversation_context_id="missing",
                question="Pourquoi ?",
            )
        )
        self.assertFalse(follow.used_context)


if __name__ == "__main__":
    unittest.main()
