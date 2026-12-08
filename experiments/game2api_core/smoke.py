"""Run the dependency-free P02 correspondence smoke."""

from __future__ import annotations

import json
from pathlib import Path

from .core import AbstractAction, GameCompiler, SyntheticProviderAdapter, check_correspondence, reduce_trace


def run() -> dict[str, object]:
    actions = [
        AbstractAction("generate", "ML-KEM-768"),
        AbstractAction("export", "synthetic-handle"),
        AbstractAction("import", "synthetic-blob"),
        AbstractAction("roundtrip", "ML-DSA-65"),
    ]
    providers = [
        SyntheticProviderAdapter("synthetic-provider-a", "provider_a"),
        SyntheticProviderAdapter("synthetic-provider-b", "provider_b"),
    ]
    rows: list[dict[str, object]] = []
    for adapter in providers:
        bundle = GameCompiler(adapter, max_steps=8).run(actions)
        correspondence = check_correspondence(bundle)
        reduced = reduce_trace(bundle, correspondence)
        rows.append(
            {
                "provider": adapter.provider_name,
                "abstract_records": len(bundle.abstract_transcript),
                "concrete_operations": len(bundle.concrete_trace),
                "correspondence_ok": correspondence,
                "reducer_preserved_correspondence": check_correspondence(reduced),
            }
        )
    return {
        "status": "CORE_SMOKE_ONLY",
        "real_provider_tested": False,
        "external_network_used": False,
        "external_commands_used": False,
        "synthetic_provider_count": len(providers),
        "results": rows,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
