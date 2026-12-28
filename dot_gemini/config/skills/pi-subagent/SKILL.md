---
name: pi-subagent
description: >-
  Spawn and communicate with observable Pi subagents via the `subagent` CLI to
  delegate work to other model providers (Claude, OpenAI Codex, DeepSeek,
  Ollama, local models, etc.). Use when the user asks for a Pi subagent or wants
  to delegate work to a non-Antigravity model/provider.
---

# Pi Subagent (`subagent` CLI)

Use the `subagent` CLI (`~/.local/bin/subagent`, backed by `pi-subagent`) to
delegate work to a separate Pi process running any model/provider configured in
Pi, in its own observable terminal (a minimized floating Rex pane inside Rex, a
herdr pane inside herdr, otherwise a tmux session; override with
`PI_SUBAGENT_BACKEND=tmux|herdr|rex`).

## Choosing a provider and model

Outside a Pi session, `PI_PROVIDER` and `PI_MODEL` are not set, so **`spawn`
always requires explicit `--provider` and `--model` flags**.

Discover configured providers and models with:

```sh
pi --list-models
```

## Spawn

Give each child a short, descriptive `--name`. Spawn prints a generated handle
(used for all subsequent commands) and an attach command:

```sh
subagent spawn \
  --name reviewer \
  --provider <provider> \
  --model <model> \
  --thinking high \
  --prompt "Complete task"
```

Useful flags:
- `--thinking <level>`: `off`, `minimal`, `low`, `medium` (default), `high`, `xhigh`, `max`.
- `--cwd <dir>`: working directory (defaults to current directory).
- `--file <path>` / `--prompt <text>`: repeatable; Pi receives all of them in the first turn.
- `--tools <names>`: comma-separated allowlist. Default Pi tools are `read,bash,edit,write`; additional built-ins are `grep,find,ls`.
  - Read-only investigation: `--tools read,grep,find,ls`
  - Investigation with commands/tests: `--tools read,bash,grep,find,ls`
  - Implementation: omit `--tools` for defaults
- Isolation flags: `--no-extensions` (keeps the subagent control bridge), `--no-skills`, `--no-prompt-templates`, `--no-context-files`.
- `--worktree <branch>`: run in a linked git worktree (herdr backend only).

Run `subagent spawn` directly without piping or redirecting its output.

## Inspect and wait

```sh
subagent status <handle>
subagent list
subagent wait <handle> [--timeout <seconds>]
```

- Outside a Pi parent session, `PI_SESSION_ID` is unset, so `subagent list`
  shows all runs under `~/.pi/agent/subagents` (not scoped to this session).
  Keep track of the handles you spawn.
- `subagent wait <handle>` follows durable session state and prints the latest
  assistant response. Default timeout is 1800s (unbounded in serial mode); run
  it as a background task or with an appropriate timeout rather than polling
  terminal output.

## Communicate

```sh
subagent rename <handle> "new name"
subagent send <handle> "message"              # idle: new prompt; busy: steers
subagent send <handle> --follow-up "message"  # busy: queued for next turn
```

Always use `subagent send`, never `rex send`, `tmux send-keys`, or `herdr pane send-text`.

## Stop

```sh
subagent stop <handle>
```

Subagents persist idle after finishing a turn and **do not auto-suspend or exit
when this conversation ends**. Explicitly stop every subagent you spawn once it
is no longer needed (closes its Rex block / herdr pane / tmux session and
removes its run directory; a `--worktree` checkout is kept).
