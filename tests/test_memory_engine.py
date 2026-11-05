"""Memory file integrity. Fixtures live in a temporary directory."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.cognitive_super_core.adapters import EngineMemoryPort
from app.memory.memory_engine import MemoryEngine, MemoryStorageError


class MemoryEngineIntegrityTests(unittest.TestCase):
    def setUp(self) -> None:
        self._directory = tempfile.TemporaryDirectory()
        self.root = Path(self._directory.name)

    def tearDown(self) -> None:
        self._directory.cleanup()

    def test_absent_file_starts_empty(self) -> None:
        path = self.root / "absent" / "memories.json"
        self.assertFalse(path.exists())
        engine = MemoryEngine(path)
        self.assertEqual(path.read_text(encoding="utf-8"), "{}")
        self.assertIsNone(engine.recall("alice", "note"))

    def test_valid_json_round_trip_and_isolation(self) -> None:
        path = self.root / "memories.json"
        engine = MemoryEngine(path)
        engine.remember("alice", "note", {"text": "alice-only"})
        engine.remember("bob", "note", {"text": "bob-only"})
        self.assertEqual(engine.recall("alice", "note").value["text"], "alice-only")
        self.assertIsNone(engine.recall("alice", "missing"))
        self.assertNotIn("alice-only", str(engine.get_all_memories("bob")))
        rebuilt = EngineMemoryPort(MemoryEngine(path))
        self.assertEqual(rebuilt.recall("alice", "note")["text"], "alice-only")
        self.assertEqual(rebuilt.recall("bob", "note")["text"], "bob-only")

    def test_invalid_json_is_not_treated_as_empty(self) -> None:
        path = self.root / "memories.json"
        path.write_bytes(b"{not json")
        before = path.read_bytes()
        engine = MemoryEngine(path)
        for call in (
            lambda: engine.recall("alice", "note"),
            lambda: engine.get_all_memories("alice"),
            lambda: engine.remember("alice", "note", {"text": "new"}),
        ):
            with self.assertRaises(MemoryStorageError):
                call()
            self.assertEqual(path.read_bytes(), before)

    def test_non_object_json_is_preserved(self) -> None:
        path = self.root / "memories.json"
        path.write_text("[]", encoding="utf-8")
        before = path.read_bytes()
        engine = MemoryEngine(path)
        with self.assertRaises(MemoryStorageError):
            engine.remember("alice", "note", {"text": "new"})
        self.assertEqual(path.read_bytes(), before)

    def test_unserializable_value_keeps_previous_record(self) -> None:
        path = self.root / "memories.json"
        engine = MemoryEngine(path)
        engine.remember("alice", "note", {"text": "kept"})
        before = path.read_bytes()
        with self.assertRaises(TypeError):
            engine.remember("alice", "note", {1, 2})
        self.assertEqual(path.read_bytes(), before)
        reloaded = MemoryEngine(path)
        self.assertEqual(reloaded.recall("alice", "note").value["text"], "kept")
        self.assertIsNone(reloaded.recall("bob", "note"))
