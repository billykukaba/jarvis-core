"""General objects come from YOLOX. Faces stay with YuNet.

The dog photograph is the YOLOX project demo image and is read by the
installed model. The missing-model case points at a path that does not
exist; it does not remove the installed file.
"""

from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.local_senses import detect_faces, detect_objects, face_status, object_status
from app.cognitive_super_core.orchestration import CognitiveSuperCore
from app.cognitive_super_core.presence import PresenceSession, engines
from app.memory.memory_engine import MemoryEngine

_DOG = Path(__file__).with_name("fixtures") / "yolox_dog.jpg"


def _core(path: Path) -> CognitiveSuperCore:
    return CognitiveSuperCore(EngineMemoryPort(MemoryEngine(path)))


def _flat(width: int, height: int, color: int = 255) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), (color, color, color)).save(buffer, format="PNG")
    return buffer.getvalue()


class ObjectDetectionTests(unittest.TestCase):
    def test_blank_image_has_no_object(self) -> None:
        seen = detect_objects(_flat(320, 240))
        self.assertTrue(seen["connected"])
        self.assertEqual(seen["source"], "yolox_nano")
        self.assertEqual(seen["objects"], [])
        self.assertFalse(seen["error"])
        self.assertFalse(seen["invented"])
        self.assertFalse(seen["image_retained"])
        tiny = detect_objects(_flat(4, 6, 180))
        self.assertEqual(tiny["objects"], [])

    def test_real_photo_returns_the_model_category_and_score(self) -> None:
        self.assertTrue(_DOG.is_file())
        seen = detect_objects(_DOG.read_bytes())
        self.assertTrue(seen["connected"])
        self.assertFalse(seen["error"])
        self.assertFalse(seen["invented"])
        self.assertTrue(seen["objects"])
        top = seen["objects"][0]
        self.assertIn(top["category"], object_status()["categories"])
        self.assertGreaterEqual(top["score"], 0.3)
        self.assertEqual(top["source"], "yolox_nano")
        self.assertGreater(top["width"], 0)
        self.assertGreater(top["height"], 0)
        self.assertEqual(top["certain"], top["score"] >= 0.5)
        path = Path(tempfile.mkdtemp()) / "memories.json"
        kept = PresenceSession(_core(path), "ada").see(_DOG.read_bytes(), authorized=True, remember=True)
        stored = path.read_text(encoding="utf-8")
        self.assertTrue(kept["stored"])
        self.assertNotIn(top["category"], stored)
        self.assertFalse(kept["image_bytes_stored"])
        self.assertEqual(kept["detected_objects"][0]["category"], top["category"])
        self.assertNotEqual(kept["face_detection_connected"], False)
        self.assertTrue(kept["object_detection_connected"])

    def test_yunet_stays_independent_of_yolox(self) -> None:
        picture = _flat(4, 6, 180)
        faces = detect_faces(picture)
        objects = detect_objects(picture)
        self.assertTrue(faces["connected"])
        self.assertTrue(face_status()["connected"])
        self.assertEqual(faces["objects"], [])
        self.assertTrue(all(item.get("source") != "yolox_nano" for item in faces["objects"]))
        self.assertTrue(objects["connected"])
        self.assertEqual(objects["objects"], [])
        self.assertNotEqual(faces["objects"], [{"category": "person"}])
        status = engines()
        self.assertTrue(status["face_detection_connected"])
        self.assertTrue(status["object_detection_connected"])
        self.assertTrue(status["installed"]["yunet"])
        self.assertTrue(status["installed"]["yolox"])

    def test_invalid_image_is_an_error_without_an_invented_object(self) -> None:
        seen = detect_objects(b"this is not an image")
        self.assertTrue(seen["error"])
        self.assertEqual(seen["reason"], "unreadable_image")
        self.assertEqual(seen["objects"], [])
        self.assertFalse(seen["invented"])

    def test_missing_model_stays_disconnected(self) -> None:
        missing = Path(tempfile.mkdtemp()) / "absent.onnx"
        seen = detect_objects(_flat(80, 60), model_path=missing)
        self.assertFalse(seen["connected"])
        self.assertEqual(seen["reason"], "model_absent")
        self.assertIn("n'est pas disponible", seen["message"])
        self.assertEqual(seen["objects"], [])
        self.assertFalse(seen["invented"])
        self.assertEqual(object_status(missing)["categories"], [])
        self.assertTrue(object_status()["connected"])
