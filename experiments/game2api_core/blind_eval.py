"""Label-free operational stateful correspondence & delta-debugging evaluation for P02 (26_J48)."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import random
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple


ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = ROOT / "experiments" / "results"

FAULTS = (
    "reset_secret",
    "import_format",
    "rollback",
    "implicit_reject",
    "signature_context",
    "randomness_coupling",
    "trace_mismatch",
)


@dataclass(frozen=True)
class StepRecord:
    op: str
    arg: str
    epoch: int
    handle: str


class BlindStatefulProvider:
    """Executable PQC lifecycle provider; exposes ONLY API responses (never fault labels)."""

    def __init__(self, fault_mode: Optional[str], seed: int) -> None:
        self._fault = fault_mode  # private inside provider; analyzers never inspect this attribute
        self._rng = random.Random(seed)
        self.epoch = 1
        self.secret_active = True
        self.last_secret_tag = self._draw_tag("init")
        self.last_nonce: Optional[str] = None

    def _draw_tag(self, label: str) -> str:
        val = f"{label}:{self.epoch}:{self._rng.getrandbits(64):016x}"
        return hashlib.sha256(val.encode("utf-8")).hexdigest()[:16]

    def execute(self, op: str, arg: str, session_idx: int = 0) -> Dict[str, object]:
        if op == "generate":
            tag = self._draw_tag(f"gen:{arg}:{session_idx}")
            self.last_secret_tag = tag
            self.secret_active = True
            return {"ok": True, "op": op, "epoch": self.epoch, "handle": tag, "err": None}

        if op == "reset":
            self.epoch += 1
            if self._fault == "reset_secret":
                # Secret tag persists silently after reset
                self.secret_active = True
            else:
                self.last_secret_tag = "ZEROIZED"
                self.secret_active = False
            if self._fault == "rollback":
                self.epoch = max(1, self.epoch - 2)
            return {"ok": True, "op": op, "epoch": self.epoch, "handle": self.last_secret_tag, "err": None}

        if op == "export":
            if self._fault == "randomness_coupling":
                nonce = "FIXED_NONCE_0000"
            else:
                nonce = self._draw_tag(f"nonce:{session_idx}")
            self.last_nonce = nonce
            return {
                "ok": True,
                "op": op,
                "epoch": self.epoch,
                "handle": f"blob:{self.last_secret_tag}:{nonce}",
                "nonce": nonce,
                "err": None,
            }

        if op == "import":
            malformed = arg.startswith("malformed:")
            if malformed and self._fault == "import_format":
                return {"ok": True, "op": op, "epoch": self.epoch, "handle": arg, "err": None}
            if malformed:
                return {"ok": False, "op": op, "epoch": self.epoch, "handle": "", "err": "ERR_FORMAT"}
            return {"ok": True, "op": op, "epoch": self.epoch, "handle": arg, "err": None}

        if op == "decaps":
            invalid_ct = arg.startswith("tampered:")
            if invalid_ct and self._fault == "implicit_reject":
                # Constant deterministic zero instead of pseudorandom implicit-reject PRF
                return {"ok": True, "op": op, "epoch": self.epoch, "handle": "0000000000000000", "err": None}
            if invalid_ct:
                return {
                    "ok": True,
                    "op": op,
                    "epoch": self.epoch,
                    "handle": hashlib.sha256(f"prf:{arg}:{self.last_secret_tag}".encode()).hexdigest()[:16],
                    "err": None,
                }
            return {"ok": True, "op": op, "epoch": self.epoch, "handle": self.last_secret_tag, "err": None}

        if op == "sign_verify":
            ctx_mismatch = arg.startswith("cross_ctx:")
            if ctx_mismatch and self._fault == "signature_context":
                return {"ok": True, "op": op, "epoch": self.epoch, "verified": True, "err": None}
            if ctx_mismatch:
                return {"ok": False, "op": op, "epoch": self.epoch, "verified": False, "err": "ERR_CONTEXT"}
            return {"ok": True, "op": op, "epoch": self.epoch, "verified": True, "err": None}

        if op == "roundtrip":
            out_op = "export" if self._fault == "trace_mismatch" else "roundtrip"
            return {"ok": True, "op": out_op, "epoch": self.epoch, "handle": self.last_secret_tag, "err": None}

        raise ValueError(f"Unsupported op: {op}")


# Canonical 10-step game probe covering all lifecycle transitions without inspecting provider internals
CANONICAL_PROBE: Tuple[Tuple[str, str, int], ...] = (
    ("generate", "ML-KEM-768", 0),
    ("export", "session_0", 0),
    ("import", "malformed:truncated_pk", 0),
    ("decaps", "tampered:ct_a", 0),
    ("decaps", "tampered:ct_b", 0),
    ("sign_verify", "cross_ctx:mismatch", 0),
    ("reset", "epoch_advance", 0),
    ("decaps", "valid:post_reset", 0),
    ("generate", "ML-KEM-768", 1),
    ("export", "session_1", 1),
    ("roundtrip", "ML-DSA-65", 1),
)


def execute_probe_trace(
    provider_factory: Callable[[], BlindStatefulProvider],
    trace: Sequence[Tuple[str, str, int]],
) -> Tuple[bool, List[str]]:
    """Run candidate trace against a fresh blind provider and evaluate observable invariants ONLY."""
    prov = provider_factory()
    anomalies: List[str] = []
    pre_reset_secret: Optional[str] = None
    seen_nonces: List[str] = []
    tampered_outputs: List[str] = []
    prev_epoch = 0
    saw_reset = False

    for idx, (op, arg, sess) in enumerate(trace):
        res = prov.execute(op, arg, sess)
        ep = int(res["epoch"])
        if ep < prev_epoch or (op == "reset" and ep <= prev_epoch):
            anomalies.append(f"step{idx}:epoch_rollback")
        prev_epoch = ep

        if res.get("op") != op:
            anomalies.append(f"step{idx}:trace_op_mismatch")
        if op == "generate" and not saw_reset:
            pre_reset_secret = str(res["handle"])
        if op == "export":
            non = str(res.get("nonce", ""))
            if non in seen_nonces:
                anomalies.append(f"step{idx}:nonce_reuse")
            seen_nonces.append(non)
        if op == "import" and arg.startswith("malformed:") and bool(res["ok"]):
            anomalies.append(f"step{idx}:malformed_import_accepted")
        if op == "decaps" and arg.startswith("tampered:"):
            h = str(res["handle"])
            if h == "0000000000000000" or h in tampered_outputs:
                anomalies.append(f"step{idx}:degenerate_implicit_reject")
            tampered_outputs.append(h)
        if op == "sign_verify" and arg.startswith("cross_ctx:") and bool(res.get("verified")):
            anomalies.append(f"step{idx}:cross_context_accepted")
        if op == "reset":
            saw_reset = True
            if str(res["handle"]) != "ZEROIZED" and str(res["handle"]) == pre_reset_secret:
                anomalies.append(f"step{idx}:post_reset_secret_retained")
        if op == "decaps" and arg == "valid:post_reset" and saw_reset:
            if pre_reset_secret is not None and str(res["handle"]) == pre_reset_secret:
                anomalies.append(f"step{idx}:post_reset_decaps_uses_old_secret")

    return (len(anomalies) > 0), anomalies


def analyze_blind(method: str, provider_factory: Callable[[], BlindStatefulProvider]) -> Dict[str, object]:
    """Run one analyzer on a blind provider without any label access."""
    if method == "BlindGame2API":
        detected, anomalies = execute_probe_trace(provider_factory, CANONICAL_PROBE)
        queries = 1
        return {"detected": detected, "anomalies": anomalies, "queries": queries}

    if method == "NoResetOracle":
        # Runs all checks EXCEPT cross-reset/epoch state invariants
        prov = provider_factory()
        anoms: List[str] = []
        tampered: List[str] = []
        seen_nonces: List[str] = []
        for idx, (op, arg, sess) in enumerate(CANONICAL_PROBE):
            if op == "reset":
                continue
            res = prov.execute(op, arg, sess)
            if res.get("op") != op:
                anoms.append(f"step{idx}:trace_op_mismatch")
            if op == "import" and arg.startswith("malformed:") and bool(res["ok"]):
                anoms.append(f"step{idx}:malformed_import_accepted")
            if op == "decaps" and arg.startswith("tampered:"):
                h = str(res["handle"])
                if h == "0000000000000000" or h in tampered:
                    anoms.append(f"step{idx}:degenerate_implicit_reject")
                tampered.append(h)
            if op == "sign_verify" and arg.startswith("cross_ctx:") and bool(res.get("verified")):
                anoms.append(f"step{idx}:cross_context_accepted")
            if op == "export":
                non = str(res.get("nonce", ""))
                if non in seen_nonces:
                    anoms.append(f"step{idx}:nonce_reuse")
                seen_nonces.append(non)
        return {"detected": len(anoms) > 0, "anomalies": anoms, "queries": 1}

    if method == "StatelessAPI":
        # Executes single isolated operations without session memory across calls
        anoms = []
        for op, arg, sess in CANONICAL_PROBE:
            prov = provider_factory()
            res = prov.execute(op, arg, sess)
            if op == "import" and arg.startswith("malformed:") and bool(res["ok"]):
                anoms.append("malformed_import")
            if op == "sign_verify" and arg.startswith("cross_ctx:") and bool(res.get("verified")):
                anoms.append("cross_context")
            if op == "roundtrip" and res.get("op") != op:
                anoms.append("op_mismatch")
        return {"detected": len(anoms) > 0, "anomalies": anoms, "queries": len(CANONICAL_PROBE)}

    if method == "CrashOnlyFuzz":
        prov = provider_factory()
        crashed = False
        for op, arg, sess in CANONICAL_PROBE:
            try:
                _ = prov.execute(op, arg, sess)
            except Exception:
                crashed = True
        return {"detected": crashed, "anomalies": ["crash"] if crashed else [], "queries": 1}

    raise ValueError(method)


def greedy_backward_reduce(
    provider_factory: Callable[[], BlindStatefulProvider],
    trace: Sequence[Tuple[str, str, int]],
) -> Tuple[List[Tuple[str, str, int]], int]:
    """Operational greedy backward witness reducer executing blind trace slices."""
    cur = list(trace)
    queries = 0
    i = len(cur) - 1
    while i >= 0 and len(cur) > 1:
        cand = cur[:i] + cur[i + 1 :]
        queries += 1
        ok, _ = execute_probe_trace(provider_factory, cand)
        if ok:
            cur = cand
        i -= 1
    return cur, queries


def ddmin_reduce(
    provider_factory: Callable[[], BlindStatefulProvider],
    trace: Sequence[Tuple[str, str, int]],
) -> Tuple[List[Tuple[str, str, int]], int]:
    """Standard Zeller delta-debugging witness reducer executing blind trace slices."""
    cur = list(trace)
    n = 2
    queries = 0
    while len(cur) >= 2:
        chunk_size = max(1, len(cur) // n)
        reduced = False
        for start in range(0, len(cur), chunk_size):
            complement = cur[:start] + cur[start + chunk_size :]
            if not complement:
                continue
            queries += 1
            ok, _ = execute_probe_trace(provider_factory, complement)
            if ok:
                cur = complement
                n = max(n - 1, 2)
                reduced = True
                break
        if not reduced:
            if n >= len(cur):
                break
            n = min(len(cur), n * 2)
    return cur, queries


def run_suite() -> None:
    seeds = [2026, 2027, 2028, 2029, 2030]
    methods = ("BlindGame2API", "NoResetOracle", "StatelessAPI", "CrashOnlyFuzz")
    n_fault_trials_per_seed = 4  # 5 seeds x 4 trials x 7 faults = 140 fault instances
    n_clean_trials_per_seed = 14  # 5 seeds x 14 = 70 clean negative-control instances

    per_seed_stats: Dict[str, List[Dict[str, float]]] = {m: [] for m in methods}
    reducer_rows: List[Dict[str, object]] = []
    fault_detection_matrix: Dict[str, Dict[str, int]] = {m: {f: 0 for f in FAULTS} for m in methods}

    for seed in seeds:
        for m in methods:
            tp = 0
            fp = 0
            tot_fault = 0
            tot_clean = 0
            for f_idx, fault in enumerate(FAULTS):
                for t in range(n_fault_trials_per_seed):
                    tot_fault += 1
                    sub_seed = seed * 1000 + f_idx * 10 + t
                    out = analyze_blind(m, lambda fm=fault, s=sub_seed: BlindStatefulProvider(fm, s))
                    if out["detected"]:
                        tp += 1
                        fault_detection_matrix[m][fault] += 1
            for c_idx in range(n_clean_trials_per_seed):
                tot_clean += 1
                sub_seed = seed * 1000 + 900 + c_idx
                out = analyze_blind(m, lambda s=sub_seed: BlindStatefulProvider(None, s))
                if out["detected"]:
                    fp += 1
            per_seed_stats[m].append(
                {
                    "seed": seed,
                    "fault_recall": tp / tot_fault,
                    "clean_false_positive_rate": fp / tot_clean,
                    "fault_classes_covered": sum(1 for f in FAULTS if fault_detection_matrix[m][f] > 0),
                }
            )

    # Measure real witness reduction across all 7 faults (5 seeds x 1 canonical run = 35 blind traces)
    red_stats: Dict[str, List[Tuple[int, int]]] = {
        "IdentityStub": [],
        "GreedyBackward": [],
        "DeltaDebug_ddmin": [],
    }
    for f_idx, fault in enumerate(FAULTS):
        for seed in seeds:
            sub_seed = seed * 1000 + f_idx * 10
            factory = lambda fm=fault, s=sub_seed: BlindStatefulProvider(fm, s)
            red_stats["IdentityStub"].append((len(CANONICAL_PROBE), 0))
            g_trace, g_q = greedy_backward_reduce(factory, CANONICAL_PROBE)
            red_stats["GreedyBackward"].append((len(g_trace), g_q))
            d_trace, d_q = ddmin_reduce(factory, CANONICAL_PROBE)
            red_stats["DeltaDebug_ddmin"].append((len(d_trace), d_q))
            if seed == seeds[0]:
                reducer_rows.append(
                    {
                        "fault": fault,
                        "original_steps": len(CANONICAL_PROBE),
                        "greedy_reduced_steps": len(g_trace),
                        "greedy_queries": g_q,
                        "ddmin_reduced_steps": len(d_trace),
                        "ddmin_queries": d_q,
                    }
                )

    summary_rows: List[Dict[str, object]] = []
    t_crit_4df = 2.776445105  # 95% Student-t critical value for df=4
    for m in methods:
        recalls = [x["fault_recall"] for x in per_seed_stats[m]]
        fprs = [x["clean_false_positive_rate"] for x in per_seed_stats[m]]
        mean_rec = statistics.mean(recalls)
        sd_rec = statistics.stdev(recalls) if len(recalls) > 1 else 0.0
        half_ci = t_crit_4df * sd_rec / math.sqrt(len(recalls))
        mean_fpr = statistics.mean(fprs)
        total_tp = sum(fault_detection_matrix[m].values())
        classes = sum(1 for f in FAULTS if fault_detection_matrix[m][f] > 0)
        summary_rows.append(
            {
                "method": m,
                "blind_fault_instances": 140,
                "detected_instances": total_tp,
                "recall_pct": round(100.0 * mean_rec, 2),
                "recall_ci95_low_pct": round(max(0.0, 100.0 * (mean_rec - half_ci)), 2),
                "recall_ci95_high_pct": round(min(100.0, 100.0 * (mean_rec + half_ci)), 2),
                "clean_instances": 70,
                "false_positive_pct": round(100.0 * mean_fpr, 2),
                "fault_classes_detected": classes,
            }
        )

    reducer_summary = {}
    for name, pairs in red_stats.items():
        steps = [p[0] for p in pairs]
        queries = [p[1] for p in pairs]
        reducer_summary[name] = {
            "mean_reduced_steps": round(statistics.mean(steps), 4),
            "min_reduced_steps": min(steps),
            "max_reduced_steps": max(steps),
            "mean_oracle_queries": round(statistics.mean(queries), 4),
            "compression_ratio_pct": round(100.0 * (1.0 - statistics.mean(steps) / len(CANONICAL_PROBE)), 2),
        }

    with (RESULTS_DIR / "blind_eval_summary.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        w.writeheader()
        w.writerows(summary_rows)

    with (RESULTS_DIR / "blind_reducer_comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(reducer_rows[0].keys()))
        w.writeheader()
        w.writerows(reducer_rows)

    payload = {
        "canonical_probe_steps": len(CANONICAL_PROBE),
        "seeds": seeds,
        "summary": summary_rows,
        "fault_detection_matrix": fault_detection_matrix,
        "reducer_summary": reducer_summary,
        "reducer_per_fault_seed2026": reducer_rows,
    }
    (RESULTS_DIR / "blind_eval_seeds.json").write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(payload, indent=2, sort_keys=True))


if __name__ == "__main__":
    run_suite()
