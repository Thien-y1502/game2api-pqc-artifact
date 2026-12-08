"""Bounded Game2API core smoke implementation.

This package intentionally uses synthetic providers only. It is a correspondence
smoke, not evidence about a real cryptographic implementation.
"""

from .core import (
    AbstractAction,
    ConcreteOperation,
    ExecutionBundle,
    GameCompiler,
    SyntheticProviderAdapter,
    check_correspondence,
    reduce_trace,
)

__all__ = [
    "AbstractAction",
    "ConcreteOperation",
    "ExecutionBundle",
    "GameCompiler",
    "SyntheticProviderAdapter",
    "check_correspondence",
    "reduce_trace",
]
