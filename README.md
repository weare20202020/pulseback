![Pulseback — Time and event triggers for Codex](assets/pulseback.svg)

**Give a Codex conversation a reason to wake up.** Ask it to check back in ten minutes, watch for a finished export, or tell you when a minimized app needs attention. A local Python process watches for the signal and sends a prompt back to the thread that started it.

[Try it in Codex](#try-it-in-codex) · [Install](#install) · [Triggers](#choose-a-trigger) · [Field tests](#what-we-verified) · [Agent instructions](SKILL.md)

> **Windows desktop · Python 3.13 · Codex CLI**  
> The watcher runs locally between events. It needs no recurring model calls or Codex scheduled tasks. A delivered prompt can start a new model turn.

## Try it in Codex

After [installation](#install), paste one of these requests into a Codex conversation.

**A ten-second check**

> Use $pulseback to wake this conversation once in 10 seconds. Reply with “Back on time.” Start the watcher, verify it started, and finish this turn.

**A job that finishes at an unpredictable time**

> Use $pulseback to watch ready.bit in this project. It starts at 0. When it changes to 1, tell me the export is ready and stop watching.

**WeChat in the background**

> Use $pulseback to notify me once when the minimized WeChat icon on my taskbar shows an alert. Leave the chat closed and do not send a message.

**Stop monitoring**

> Stop $pulseback in this thread and verify that the watcher exited.

## How it works

```mermaid
flowchart LR
    A["Codex thread"] -->|Starts| B["Local watcher"]
    C["Timer or desktop event"] -->|Matches a rule| B
    B -->|Queues a fixed prompt| D["Codex queue"]
    D -->|Same thread ID| A
```

Pulseback captures `CODEX_THREAD_ID` at startup. Each thread has its own lock, log and stop signal. One watcher can handle several rules. The same thread receives the prompt even if you switch to another conversation.

**What wakes up?** A Codex conversation receives a text prompt. The supplied launcher explicitly asks the model to use no tools. Reading chats, replying to contacts and clicking through apps are outside this release. The prompt instruction alone is not a security sandbox.

## What we verified

| Test | Observed result |
| --- | --- |
| Two independent file transitions | Each change from `0` to `1` produced a reply in the originating desktop thread. |
| WeChat minimized on Windows | A real incoming reply coincided with a taskbar alert. The watcher detected the alert, queued a prompt and the original conversation received notifications. |
| Delivery to an open desktop thread | Direct CLI resume encountered an active writer conflict. Queue delivery reached the open thread. |
| One-shot timer | A five-second test fired on schedule. The original direct-resume attempt failed on the open desktop thread. Use the queue example below to check delivery on your machine. |
| Automated tests | Creator binding, missing IDs, per-thread stop isolation, icon movement, visual alert detection and reset behavior. |

> **An alert is a visual signal.** In the WeChat test, the watcher saw the taskbar button change. We opened the chat separately to verify the incoming reply. Repeated alerts can produce multiple wakes, and several messages can share one alert. Start with `"once": true`.

## Install

Use an interactive Windows session with a signed-in Codex desktop app, a local session history and a `codex.exe` that supports `queue --thread --message --resume`. This skill depends on the local Codex environment. A standalone ChatGPT web conversation cannot run the watcher.

From the extracted repository root in PowerShell, run the following commands for a fresh installation.

```powershell
python --version
codex.exe queue --help
python -m pip install --target "$env:LOCALAPPDATA\DesktopWake\lib" -r requirements.txt

$skill = Join-Path $HOME '.agents\skills\pulseback'
New-Item -ItemType Directory -Path $skill -Force | Out-Null
Copy-Item -Path SKILL.md, README.md, requirements.txt, agents, scripts, examples, assets -Destination $skill -Recurse
```

Open a new Codex thread and invoke `$pulseback`. The runtime keeps the original `DesktopWake` data directory for compatibility.

## Run a first check

Ask Codex to execute these commands **inside the thread that should receive the notification**. A standalone terminal normally lacks the thread ID.

### 1. Verify the local timer

```powershell
$skill = Join-Path $HOME '.agents\skills\pulseback'
$script = Join-Path $skill 'scripts\wake.py'
$rules = Join-Path $skill 'examples\timer.json'
if (-not $env:CODEX_THREAD_ID) { throw 'Run this from the owning Codex thread.' }
python $script status
```

If a watcher is running, preserve its rules before making changes. Otherwise run a dry check. The example exits after ten seconds and writes a `dry_hit` without contacting Codex.

```powershell
python $script probe $rules
python $script dry $rules
python $script status
```

### 2. Send one wake

```powershell
$dir = Join-Path $env:LOCALAPPDATA "DesktopWake\threads\$env:CODEX_THREAD_ID"
Start-Process python -WindowStyle Hidden -WorkingDirectory (Get-Location).Path `
  -ArgumentList ('"{0}" run "{1}"' -f $script, $rules) `
  -RedirectStandardError "$dir\runtime.err"
Start-Sleep -Seconds 2
python $script status
```

Let the current turn finish. Look for **Pulseback reached the original thread.** The watcher exits after the one-shot rule runs. If the message is missing, check [delivery diagnostics](#delivery-diagnostics).

### 3. Stop an ongoing watch

```powershell
python $script stop
Start-Sleep -Seconds 3
python $script status
```

Stopping applies to every rule in the current thread. Messages already in the queue may still arrive.

## Choose a trigger

| Event | What it detects | Rule fields |
| --- | --- | --- |
| [`timer`](examples/timer.json) | One delay measured from watcher startup | `seconds` as a positive integer |
| [`bit`](examples/signal.json) | A file changes from `0` to `1` | `path` relative to the launch directory or absolute |
| `process` | Any process with the exact executable name starts, or the last one exits | `process`, optional `edge` |
| `window` | A matching top-level window appears or disappears | `process`, optional `title` substring |
| `element` | A name or automation ID appears in the Windows accessibility tree | `process`, `text` or `automationId`, optional `title` and `control` |
| `visual` | A foreground window region changes between samples | `process`, `region` as [left, top, width, height] in pixels, optional `threshold` (18) |
| [`wechat_taskbar`](examples/wechat.json) | The visible WeChat taskbar button shows a red badge, underline or tinted background | `delivery` must be `queue` |

### Combine rules

Save a UTF-8 JSON array. Give each rule a unique `id` of 1–50 letters, digits, hyphens or underscores. Set a fixed `task` describing the response. Restart the watcher to load edits.

```json
[
  {
    "id": "export-finished",
    "event": "element",
    "process": "msedge.exe",
    "title": "Export Center",
    "text": "Export complete",
    "delivery": "queue",
    "once": true,
    "task": "Tell me the export page shows completion."
  },
  {
    "id": "editor-closed",
    "event": "process",
    "process": "notepad.exe",
    "edge": "exit",
    "delivery": "queue",
    "once": true,
    "task": "Tell me all Notepad processes have closed."
  }
]
```

- **Baseline** — The first sample establishes current state. Use `initial: true` for an immediate match on a presence rule. For a file signal, let the watcher observe `0` before writing `1`.
- **Frequency** — The loop normally sleeps two seconds between scans, or 250 ms when a WeChat rule is present. Short changes may be missed. Timers can shorten the sleep.
- **Repeat behavior** — A recurring rule uses a 120-second cooldown by default. Set `cooldown` in seconds. Pending hits for the same rule can merge. The watcher attempts at most 12 launches per rolling hour per run and drops excess hits.
- **Visibility** — Web controls must be exposed to Windows UI Automation. A title match cannot verify a site's identity. Keep the WeChat button visible on the primary taskbar. Hidden taskbars, theme changes, screen locks and sleep can interrupt detection.
- **Privacy** — Visual checks run in memory. Element text stays local unless `includeText: true` forwards up to 500 characters on entry. Use it only with permission. Prompts, logs and diagnostics can contain sensitive information.

## Delivery diagnostics

| Evidence | Meaning |
| --- | --- |
| `dry_hit` | The condition matched during a local test. |
| `hit` | The live watcher saw the event. |
| `queued` | The CLI accepted the message. A resume warning can still appear in the matching `.stderr` file. |
| A reply in the intended thread | End-to-end delivery is confirmed. |
| `failed`, `scan_error` or `launch_error` | Inspect the per-thread log and error output. |
| `rate_limited` | The watcher dropped this attempt after reaching its hourly cap. |

Use `python $script status` for recent events. Logs are under `%LOCALAPPDATA%\DesktopWake\threads\<thread-id>\`. If `queued` appears without a reply, let the active turn finish and check the queue before retrying.

**Always set `"delivery": "queue"` for desktop use.** Omitting it selects the legacy read-only `codex exec resume` path. That path can fail when the desktop app holds the thread open. A successful direct invocation logs `reply` and saves its text locally.

## Development

Run the Windows test suite from the repository root. These tests use mocks and synthetic frames. They do not contact a real chat.

```powershell
python -B -m unittest discover -s tests -v
```

[Agent guide](SKILL.md) · [Watcher](scripts/wake.py) · [Visual detector](scripts/taskbar.py) · [Example rules](examples/)
