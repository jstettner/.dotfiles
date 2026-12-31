"""Share reviewed T3 preferences without copying either live settings file."""

import json
from pathlib import Path
import sys

SOURCE = Path(__file__).resolve().parents[1]
DETAILS = ("workspace", "openIn", "scripts", "branch", "git", "repositories",
           "servers", "automations", "relationships", "tasks", "usage", "context",
           "environment", "machineLoad")

# Closed sets for string preferences. Paths, prompts, names and new object fields
# must never pass through just because a parent key is managed.
SCHEMAS = {
    "settings.json": {
        "storageCleanup": {"worktreeAfterDays": int},
        "worktreesDirectory": ("~/wt", ""),
        "agentFeedback": {"mode": ("off", "on-request")},
        "telemetryTier": ("off",),
        "defaultAutoPull": bool,
        "idleCompaction": ("default", "onReturn", "beforeCacheExpires"),
        "sidebarAutoSettleOnMerge": bool,
        "defaultTheme": ("orbit", "sky-chat-links", ""),
        "branchNamingMode": ("semantic", "static"),
        "branchNamePrefix": ("", "t3"),
        "sourceControlWritingStyle": {"mode": ("conventional_commits",)},
        "pullRequestMergeMethod": ("merge", "squash", "rebase", None),
    },
    "client-settings.json": {
        "panelAnimationDurationMs": int,
        "confirmQuit": ("hold", "double-click"),
        "diffFilesCollapsed": bool,
        "diffLayout": ("stacked", "split"),
        "proactivePanelsEnabled": bool,
        "threadDetailsItems": {name: bool for name in DETAILS},
        "threadDetailsOrder": list,
        "telemetryTier": ("off",),
    },
}


def select(settings, schema):
    if not isinstance(settings, dict):
        raise ValueError("Expected a T3 settings object")
    selected = {}
    for key, rule in schema.items():
        if key not in settings:
            continue
        value = settings[key]
        if isinstance(rule, dict):
            nested = select(value, rule)
            if nested:
                selected[key] = nested
        elif rule is list and isinstance(value, list):
            selected[key] = [v for v in value if v in DETAILS]
        elif rule is int and (type(value) is int or (key == "worktreeAfterDays" and value is None)):
            selected[key] = value
        elif rule is bool and type(value) is bool:
            selected[key] = value
        elif isinstance(rule, tuple) and value in rule:
            selected[key] = value
    return selected


def merge(current, updates):
    for key, value in updates.items():
        if isinstance(value, dict):
            merge(current.setdefault(key, {}), value)
        elif key == "threadDetailsOrder":
            current[key] = value + [v for v in current.get(key, []) if v not in DETAILS]
        else:
            current[key] = value


def modify(name, raw, snapshot):
    schema = SCHEMAS[name]
    if select(snapshot, schema) != snapshot:
        raise ValueError(f"Unreviewed setting in T3 snapshot for {name}")
    current = json.loads(raw) if raw.strip() else {}
    if select(current, schema) == snapshot:
        return raw
    merge(current, snapshot)
    formatting = {"indent": 2} if name == "settings.json" else {"separators": (",", ":")}
    return json.dumps(current, ensure_ascii=False, **formatting) + "\n"


def capture(userdata, templates):
    for name, schema in SCHEMAS.items():
        path = userdata / name
        if path.is_file():
            selected = select(json.loads(path.read_text()), schema)
            (templates / ("t3-" + name)).write_text(json.dumps(selected, indent=2) + "\n")


if __name__ == "__main__":
    templates = SOURCE / ".chezmoitemplates"
    if sys.argv[1:] == ["capture"]:
        capture(Path.home() / ".t3/userdata", templates)
    elif len(sys.argv) == 3 and sys.argv[1] == "modify" and sys.argv[2] in SCHEMAS:
        name = sys.argv[2]
        snapshot = json.loads((templates / ("t3-" + name)).read_text())
        sys.stdout.write(modify(name, sys.stdin.read(), snapshot))
    else:
        sys.exit("usage: t3_settings.py capture | modify <settings filename>")
