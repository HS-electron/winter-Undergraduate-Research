"""Shared run metadata and scalar export for Microduck experiments."""

import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import mkdtemp

PROJECT = Path(__file__).resolve().parents[1]
DATA = PROJECT / "experiment_logging/data"


def seed_value(value: str) -> int:
    seed = int(value)
    if not 0 <= seed < 2**32:
        raise ValueError("seed must be between 0 and 4294967295")
    return seed


def new_run(group: str, label: str) -> Path:
    destination = DATA / group
    destination.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return Path(mkdtemp(prefix=f"{started}-{label}-", dir=destination))


def file_info(path: Path) -> dict:
    path = path.resolve()
    return {
        "path": str(path.relative_to(PROJECT) if path.is_relative_to(PROJECT) else path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def git_commit(directory: Path) -> str | None:
    result = subprocess.run(
        ["git", "-C", str(directory), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def write_json(path: Path, values: dict) -> None:
    path.write_text(json.dumps(values, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def export_scalars(run_dir: Path, output: Path | None = None) -> int:
    """Export the PPO runner's TensorBoard scalars without parsing terminal output."""
    from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

    events = EventAccumulator(str(run_dir), size_guidance={"scalars": 0}).Reload()
    rows = [
        (event.step, metric, event.value, event.wall_time)
        for metric in events.Tags()["scalars"]
        for event in events.Scalars(metric)
    ]
    if rows:
        with (output or run_dir / "training_metrics.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(("step", "metric", "value", "wall_time_epoch_s"))
            writer.writerows(sorted(rows))
    return len(rows)
