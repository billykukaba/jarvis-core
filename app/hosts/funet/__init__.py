"""FUNET host pack for Jarvis Core.

Import adapters explicitly:
  from app.hosts.funet.adapter import FunetHostAdapter
  from app.hosts.funet.feature_catalog import FUNET_FEATURES
"""

__all__ = ["FunetHostAdapter", "FUNET_FEATURES"]


def __getattr__(name: str):
    if name == "FunetHostAdapter":
        from app.hosts.funet.adapter import FunetHostAdapter

        return FunetHostAdapter
    if name == "FUNET_FEATURES":
        from app.hosts.funet.feature_catalog import FUNET_FEATURES

        return FUNET_FEATURES
    raise AttributeError(name)
