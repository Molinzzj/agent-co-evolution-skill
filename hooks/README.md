# SessionStart hook: shell & interpreter compatibility

The `SessionStart` hook in [`hooks.json`](hooks.json) is optional — the six skills work
without it. It only adds a startup probe, a throttled update check (6h) and a throttled
Capability Radar check (14d).

## What the default command does

```text
python3 -c "<loader>" || python -c "<loader>"
```

The loader locates `hooks/session_start.py` via `CLAUDE_PLUGIN_ROOT` /
`CODEBUDDY_PLUGIN_ROOT` / `PLUGIN_ROOT` and runs it with `runpy`.

The `||` fallback exists because the two interpreter names do not overlap:

| Platform | `python3` | `python` |
| --- | --- | --- |
| macOS (system / Homebrew) | present | usually absent |
| Debian / Ubuntu (default) | present | absent (unless `python-is-python3`) |
| Windows (python.org installer) | absent | present |

A single JSON file cannot cover all shells with one string: no sequencing operator is
valid in POSIX sh, `cmd.exe` and PowerShell 5.1 at the same time (`;` is invalid in
`cmd.exe`, `&` backgrounds in POSIX sh, `||` is a **parse error** in PowerShell 5.1).

## Measured behaviour

| Shell | `python3 … || python …` | Notes |
| --- | --- | --- |
| bash / zsh | works (exit 0) | reference case |
| `cmd.exe` | works (exit 0) | when `python3` is missing, cmd prints `'python3' is not recognized…` on stderr once per session; the hook output is unaffected |
| PowerShell 5.1 | **fails** (`ParserError` at `||`, exit 1) | no hook output at all — silent loss of the feature |

## If your host runs hooks through PowerShell 5.1

Replace the `SessionStart` block in `hooks/hooks.json` with the block from
[`hooks.powershell.json`](hooks.powershell.json) — a single `python -c` call with no
shell operators, verified working under PowerShell 5.1 (`rc=0`).

Before switching, confirm `python` is available on `PATH` in PowerShell:

```powershell
'{}' | python -c "import sys; print(sys.version)"
```

If you are on Windows but your host runs hooks through Git Bash or `cmd.exe`, keep the
default file.

## Debugging by hand

```bash
# POSIX
echo '{}' | python3 hooks/session_start.py --format text

# PowerShell
'{}' | python -c "import runpy; runpy.run_path('hooks/session_start.py', run_name='__main__')"
```

`session_start.py` never raises in hook mode: it prints `{}` and exits 0 on any internal
failure, so a broken optional check can never block a session.
