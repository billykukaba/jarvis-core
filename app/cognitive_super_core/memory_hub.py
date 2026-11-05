"""Single memory port shared by the cycle, the catalogs, and the services.

A private RAM genome is not created here. Callers that already hold a
MemoryEngine bind it. Catalog code that runs before that binding uses one
temporary file for the process, never the project data file.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from threading import RLock
from typing import Any

from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.memory_layer import MemoryGenome, MemoryPort
from app.memory.memory_engine import MemoryEngine

_lock = RLock()
_port: MemoryPort | None = None
_genome: MemoryGenome | None = None


def bind_central_memory(engine: MemoryEngine) -> EngineMemoryPort:
    port = EngineMemoryPort(engine)
    adopt_port(port)
    return port


def adopt_port(port: MemoryPort) -> MemoryGenome:
    global _port, _genome
    with _lock:
        if port is _port and _genome is not None:
            return _genome
        _port = port
        _genome = MemoryGenome(port)
        return _genome


def central_genome() -> MemoryGenome:
    with _lock:
        if _genome is None:
            directory = Path(tempfile.mkdtemp(prefix="omni-memory-"))
            bind_central_memory(MemoryEngine(directory / "memories.json"))
        return _genome


def central_port() -> MemoryPort:
    central_genome()
    assert _port is not None
    return _port


def connect_registered_memory(
    engine: MemoryEngine,
    *,
    habit_engine: Any,
    long_term_memory: Any,
    conversation_history: Any,
    personality_engine: Any,
) -> EngineMemoryPort:
    """Point the service singletons at the same engine as the catalogs."""
    port = bind_central_memory(engine)
    habit_engine.attach_port(port)
    long_term_memory.attach_port(port)
    conversation_history.attach_port(port)
    personality_engine.attach_port(port)
    return port
