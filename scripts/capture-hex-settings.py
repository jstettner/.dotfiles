"""Capture only changes to output values for previously reviewed Hex phrases."""

import json
from pathlib import Path
import sys


def capture(current_path, snapshot_path):
    current = json.loads(current_path.read_text())["dictation_processing"]
    snapshot = json.loads(snapshot_path.read_text())
    outputs = {r["matched_phrase"]: r["output"] for r in current["default_mode"]["replacements"]}
    for rule in snapshot["default_mode"]["replacements"]:
        if rule["matched_phrase"] in outputs:
            value = outputs[rule["matched_phrase"]]
            if not isinstance(value, str):
                raise ValueError("Expected a string for the Hex replacement")
            rule["output"] = value
    snapshot_path.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    capture(*(Path(arg) for arg in sys.argv[1:]))
