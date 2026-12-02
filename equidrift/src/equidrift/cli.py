"""Phase 1 CLI. Run from the project directory with PYTHONPATH=src."""

import argparse
from datetime import datetime, timezone
import importlib.metadata as metadata
import json
from pathlib import Path
import platform
import subprocess
import sys

import yaml
import pandas as pd

from .data.ingest import checksum, ingest
from .data.cases import build_cases


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, default=str) + "\n")


def prepare(config, config_path):
    path = Path(config["dataset"]["file"])
    expected = config["dataset"]
    actual_sha, actual_md5 = checksum(path), checksum(path, "md5")
    if actual_md5 != expected["expected_md5"]:
        raise ValueError("Dataset MD5 differs from official record")
    if expected.get("expected_sha256") and actual_sha != expected["expected_sha256"]:
        raise ValueError("Dataset SHA256 differs from frozen configuration")
    counts = ingest(path, config["processed_dir"])
    for actual_key, expected_key in [("cases", "expected_cases"), ("events", "expected_events")]:
        if counts[actual_key] != expected[expected_key]:
            raise ValueError(f"Unexpected {actual_key}: {counts[actual_key]}")
    if len(counts["activities"]) != expected["expected_activities"]:
        raise ValueError("Unexpected distinct activity count")
    cases, labels, diagnostics = build_cases(config)
    out = Path(config["output_dir"])
    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "run_id": "phase1", "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "implementation": "independent_reimplementation_from_public_XES",
        "original_source_status": "user_confirmed_no_original_code",
        "data": {"file": str(path), "bytes": path.stat().st_size, "sha256": actual_sha,
                 "md5": actual_md5, "official_md5_matches": True, **expected},
        "config_sha256": checksum(config_path), "python": sys.version,
        "platform": platform.platform(),
        "packages": {d.metadata["Name"]: d.version for d in metadata.distributions()},
        "counts": counts, "diagnostics": diagnostics,
    }
    manifest["code_sha256"] = {str(p): checksum(p) for p in sorted(Path("src").rglob("*.py"))}
    write_json(out / "run_manifest.json", manifest)
    flow = {"raw_cases": len(cases), "raw_events": counts["events"], "observation_end": diagnostics["observation_end"], "horizons": {}}
    for h, group in labels.groupby("horizon_days"):
        eligible = group.loc[group.eligible]
        flow["horizons"][str(h)] = {
            "eligible": int(group.eligible.sum()), "excluded_followup": int((~group.eligible).sum()),
            "eligibility_boundary": (pd.Timestamp(diagnostics["observation_end"]) - pd.Timedelta(days=int(h))).isoformat(),
            "latest_eligible_arrival": None if eligible.empty else eligible.arrival.max().isoformat(),
            "accepted_within_horizon": int(eligible.outcome.sum()),
            "periods": eligible.merge(cases[["case_id", "period"]], on="case_id").period.value_counts().to_dict(),
        }
    write_json(out / "cohort_flow.json", flow)
    cases.groupby(["loan_goal", "group"], dropna=False).size().rename("n").to_csv(out / "group_mapping_audit.csv")
    print(json.dumps({"cases": len(cases), "events": counts["events"], "sha256": actual_sha, "horizons": flow["horizons"], "goals": diagnostics["loan_goal_counts"]}, indent=2))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["prepare", "audit"])
    p.add_argument("--config", default="config/data.yaml")
    args = p.parse_args()
    config = yaml.safe_load(Path(args.config).read_text())
    if args.command == "prepare":
        prepare(config, args.config)
    else:
        from .audit.original_results import audit
        audit(config)


if __name__ == "__main__":
    main()
