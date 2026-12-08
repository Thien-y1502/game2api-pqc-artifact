"""Small, dependency-free correspondence core for the P02 bounded smoke.

The adapter deliberately produces synthetic values. No real keys, network
calls, external commands, or cryptographic provider are used here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
from typing import Any, Iterable


@dataclass(frozen=True)
class AbstractAction:
    """Typed action in the bounded abstract game alphabet."""

    kind: str
    value: str = ""


@dataclass(frozen=True)
class ConcreteOperation:
    """Concrete provider operation emitted by an adapter."""

    name: str
    args: tuple[tuple[str, str], ...] = ()


@dataclass
class ExecutionBundle:
    abstract_transcript: list[dict[str, str]] = field(default_factory=list)
    concrete_trace: list[ConcreteOperation] = field(default_factory=list)
    observations: list[dict[str, str]] = field(default_factory=list)


class SyntheticProviderAdapter:
    """A safe synthetic provider used only to exercise correspondence logic."""

    ALLOWED_ACTIONS = {"generate", "export", "import", "roundtrip"}

    def __init__(self, provider_name: str, operation_prefix: str) -> None:
        self.provider_name = provider_name
        self.operation_prefix = operation_prefix
        self._state: dict[str, str] = {}

    def reset(self) -> None:
        self._state.clear()

    def compile_action(self, action: AbstractAction) -> list[ConcreteOperation]:
        if action.kind not in self.ALLOWED_ACTIONS:
            raise ValueError(f"unsupported bounded action: {action.kind}")
        if action.kind == "generate":
            return [ConcreteOperation(f"{self.operation_prefix}.generate", (("family", action.value),))]
        if action.kind == "export":
            return [ConcreteOperation(f"{self.operation_prefix}.export", (("handle", action.value),))]
        if action.kind == "import":
            return [ConcreteOperation(f"{self.operation_prefix}.import", (("blob", action.value),))]
        return [
            ConcreteOperation(f"{self.operation_prefix}.generate", (("family", action.value),)),
            ConcreteOperation(f"{self.operation_prefix}.roundtrip", (("family", action.value),)),
        ]

    def execute(self, operation: ConcreteOperation) -> dict[str, str]:
        """Execute a deterministic synthetic operation without external effects."""
        digest_input = f"{self.provider_name}|{operation.name}|{operation.args}".encode()
        token = hashlib.sha256(digest_input).hexdigest()[:16]
        if operation.name.endswith("generate"):
            self._state["handle"] = token
            return {"event": "generated", "token": token}
        if operation.name.endswith("export"):
            return {"event": "exported", "token": token}
        if operation.name.endswith("import"):
            self._state["handle"] = token
            return {"event": "imported", "token": token}
        return {"event": "roundtrip", "token": token}

    def reify(self, operation: ConcreteOperation, observation: dict[str, str]) -> dict[str, str]:
        """Map concrete output back to the abstract observation vocabulary."""
        event = observation["event"]
        return {"provider": self.provider_name, "op": operation.name.rsplit(".", 1)[-1], "event": event}


class GameCompiler:
    """Compile and execute a bounded sequence against one synthetic adapter."""

    def __init__(self, adapter: SyntheticProviderAdapter, max_steps: int = 8) -> None:
        if max_steps < 1:
            raise ValueError("max_steps must be positive")
        self.adapter = adapter
        self.max_steps = max_steps

    def run(self, actions: Iterable[AbstractAction]) -> ExecutionBundle:
        actions = list(actions)
        if len(actions) > self.max_steps:
            raise ValueError("bounded execution exceeds max_steps")
        self.adapter.reset()
        bundle = ExecutionBundle()
        for action in actions:
            for operation in self.adapter.compile_action(action):
                observation = self.adapter.execute(operation)
                bundle.concrete_trace.append(operation)
                bundle.observations.append(observation)
                bundle.abstract_transcript.append(
                    {"action": action.kind, "value": action.value, **self.adapter.reify(operation, observation)}
                )
        return bundle


def check_correspondence(bundle: ExecutionBundle) -> bool:
    """Check that every concrete operation has exactly one abstract observation."""
    if len(bundle.concrete_trace) != len(bundle.observations):
        return False
    if len(bundle.concrete_trace) != len(bundle.abstract_transcript):
        return False
    required = {"action", "value", "provider", "op", "event"}
    return all(required.issubset(record) for record in bundle.abstract_transcript)


def reduce_trace(bundle: ExecutionBundle, predicate: bool) -> ExecutionBundle:
    """Conservative reducer: remove nothing unless a supplied predicate holds.

    This is intentionally conservative for the smoke. A real reducer must prove
    preservation of both the abstract predicate and concrete correspondence.
    """
    if not predicate:
        return bundle
    return ExecutionBundle(
        abstract_transcript=list(bundle.abstract_transcript),
        concrete_trace=list(bundle.concrete_trace),
        observations=list(bundle.observations),
    )
