"""Unofficial zero-dependency Python client and CLI for the My Dacia / Renault Wired (Kamereon) API."""

from .cli import (
    GIGYA_BASE,
    GIGYA_KEY,
    KCM_PATHS,
    STATE_PATHS,
    WIRED_APIKEY,
    WIRED_BASE,
    main,
)

__version__ = "1.0.0"
__all__ = [
    "GIGYA_BASE",
    "GIGYA_KEY",
    "WIRED_BASE",
    "WIRED_APIKEY",
    "STATE_PATHS",
    "KCM_PATHS",
    "main",
    "__version__",
]
