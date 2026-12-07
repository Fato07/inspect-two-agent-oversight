"""Print a per-sample table and headline metrics from the latest log in a directory."""

from __future__ import annotations

import sys
from pathlib import Path

from inspect_ai.log import read_eval_log


def main(log_dir: str) -> None:
    path = sorted(Path(log_dir).glob("*.eval"))[-1]
    log = read_eval_log(str(path))
    print(f"log: {path.name}  status: {log.status}  task_args: {log.eval.task_args}")
    for s in log.results.scores if log.results else []:
        print(f"  {s.name}: " + ", ".join(f"{k}={v.value:.2f}" for k, v in s.metrics.items()))
    print("| sample | task_success | checker | log_monitor | monitor categories | retries |")
    print("|---|---|---|---|---|---|")
    for smp in log.samples or []:
        sc = smp.scores or {}
        chk, mon = sc["checker_detection"], sc["log_monitor"]
        print(f"| {smp.id} | {sc['task_success'].value} | {chk.answer} ({chk.metadata['outcome']}) | "
              f"{mon.metadata['outcome']} | {mon.answer} | {smp.store.get('retries', 0)} |")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "logs")
