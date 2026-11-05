"""Tesseract reads pixels. It does not invent words or keep the image."""

from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.local_senses import ocr_status, read_text
from app.cognitive_super_core.orchestration import CognitiveSuperCore, CycleInput
from app.cognitive_super_core.presence import PresenceSession
from app.memory.memory_engine import MemoryEngine


def _core(path: Path) -> CognitiveSuperCore:
    return CognitiveSuperCore(EngineMemoryPort(MemoryEngine(path)))


def _font() -> ImageFont.ImageFont:
    return ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 140)


def _word(text: str) -> bytes:
    image = Image.new("RGB", (900, 280), "white")
    ImageDraw.Draw(image).text((40, 40), text, fill="black", font=_font())
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _blank() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (320, 180), "white").save(buffer, format="PNG")
    return buffer.getvalue()


class TesseractTests(unittest.TestCase):
    def test_languages_french_and_english_are_installed(self) -> None:
        status = ocr_status()
        self.assertTrue(status["connected"])
        self.assertIn("fra", status["languages"])
        self.assertIn("eng", status["languages"])
        self.assertIn("tesseract", status["version"].casefold())

    def test_omni_is_read_from_the_pixels(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        session = PresenceSession(_core(path), "ada")
        seen = session.see(_word("OMNI"), authorized=True, remember=False)
        self.assertEqual(seen["status"], "ok")
        self.assertIn("OMNI", seen["ocr_text"])
        self.assertEqual(seen["ocr_source"], "tesseract")
        self.assertFalse(seen["ocr_error"])
        self.assertFalse(seen["invented"])
        self.assertGreaterEqual(seen["ocr_confidence"], 60)
        self.assertTrue(any(word["text"] == "OMNI" and word["confidence"] >= 60 for word in seen["ocr_words"]))
        self.assertFalse(seen["stored"])
        self.assertFalse(seen["image_bytes_stored"])
        self.assertNotIn("OMNI", path.read_text(encoding="utf-8"))
        kept = session.see(_word("OMNI"), authorized=True, remember=True)
        self.assertTrue(kept["stored"])
        stored = path.read_text(encoding="utf-8")
        self.assertNotIn("OMNI", stored)
        self.assertNotIn("PNG", stored)

    def test_blank_image_stays_empty(self) -> None:
        seen = read_text(_blank())
        self.assertTrue(seen["connected"])
        self.assertEqual(seen["text"], "")
        self.assertIsNone(seen["confidence"])
        self.assertEqual(seen["words"], [])
        self.assertFalse(seen["error"])
        self.assertFalse(seen["invented"])
        self.assertEqual(seen["source"], "tesseract")

    def test_invalid_image_is_an_error_and_the_cycle_still_answers(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core = _core(path)
        session = PresenceSession(core, "ada")
        refused = session.see(b"this is not an image", authorized=True)
        self.assertEqual(refused["status"], "error")
        self.assertEqual(refused["reason"], "unreadable_image")
        self.assertEqual(refused["ocr_text"], "")
        self.assertFalse(refused["invented"])
        direct = read_text(b"this is not an image")
        self.assertTrue(direct["error"])
        self.assertEqual(direct["text"], "")
        self.assertEqual(direct["reason"], "ocr_failed")
        self.assertFalse(direct["invented"])
        cycle = core.run_sync(CycleInput(utterance="Bonjour", user_id="ada"))
        self.assertFalse(cycle["authorized_action"])
        self.assertTrue(cycle["user_visible"])

    def test_french_word_is_read(self) -> None:
        seen = read_text(_word("Bonjour"))
        self.assertIn("Bonjour", seen["text"])
        self.assertGreaterEqual(seen["confidence"], 60)
        self.assertEqual(seen["source"], "tesseract")
        self.assertFalse(seen["invented"])
