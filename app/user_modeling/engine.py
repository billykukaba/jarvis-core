"""User Modeling Engine façade (Étape 34)."""

from __future__ import annotations

from typing import Any

from app.user_modeling.modeling_core import UserModelingCore


class UserModelingEngine:
    def __init__(self, **kwargs: Any) -> None:
        self.core = UserModelingCore(**kwargs)

    def bind(self, **kwargs: Any) -> None:
        self.core.bind(**kwargs)

    def status(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.status(**kwargs)

    def get(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.get(**kwargs)

    def snapshot(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.snapshot(**kwargs)

    def observe(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.observe(**kwargs)

    def explicit(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.explicit(**kwargs)

    def correct(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.correct(**kwargs)

    def adapt(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.adapt(**kwargs)

    def explain(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.explain(**kwargs)

    def alias_set(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.alias_set(**kwargs)

    def alias_resolve(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.alias_resolve(**kwargs)

    def edit(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.edit(**kwargs)

    def delete(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.delete(**kwargs)

    def reset(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.reset(**kwargs)

    def prefs_get(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.prefs_get(**kwargs)

    def prefs_set(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.prefs_set(**kwargs)

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.assist(**kwargs)
