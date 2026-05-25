# Windows User Environment Fallback Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Allow Sentinel tools launched by Claude Desktop on Windows to use user-scoped Azure configuration values without embedding them in `claude_desktop_config.json`.

**Architecture:** `config.py` continues to prefer the child process environment. When a required value is missing and the server is running on Windows, it reads only the missing names from `HKCU\Environment` through the standard-library `winreg` module; missing values continue to produce the existing structured tool error.

**Tech Stack:** Python 3.11+, standard library `os`, `sys`, `winreg`, `pytest`, Claude Desktop MCP over `uvx`.

---

### Task 1: Windows User Environment Resolution

**Files:**
- Modify: `tests/test_config.py`
- Modify: `config.py`

- [ ] **Step 1: Write the failing public behavior test**

```python
import sys
from unittest.mock import MagicMock, patch


def test_get_config_reads_windows_user_environment_when_process_env_missing():
    user_values = {
        "AZURE_SUBSCRIPTION_ID": "sub-user",
        "AZURE_RESOURCE_GROUP": "rg-user",
        "SENTINEL_WORKSPACE_NAME": "ws-user",
        "LOG_ANALYTICS_WORKSPACE_ID": "la-user",
    }
    mock_winreg = MagicMock()
    mock_winreg.HKEY_CURRENT_USER = object()
    mock_winreg.QueryValueEx.side_effect = (
        lambda _key, name: (user_values[name], 1)
    )

    with (
        patch.dict(os.environ, {}, clear=True),
        patch.object(sys, "platform", "win32"),
        patch.dict(sys.modules, {"winreg": mock_winreg}),
    ):
        from config import get_config

        assert get_config() == user_values
```

For the existing tests that require missing values, wrap the calls with
`patch.object(sys, "platform", "linux")` so their expected error does not
depend on values present in the Windows user profile running the tests.

- [ ] **Step 2: Run the test to verify RED**

Run: `python -m pytest -v tests\test_config.py::test_get_config_reads_windows_user_environment_when_process_env_missing`

Expected: FAIL because `get_config()` reads only the child process environment and reports missing variables.

- [ ] **Step 3: Implement the minimal fallback**

```python
import os
import sys


def _get_windows_user_environment() -> dict[str, str]:
    import winreg

    values: dict[str, str] = {}
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            for name in _REQUIRED:
                try:
                    value, _ = winreg.QueryValueEx(key, name)
                except FileNotFoundError:
                    continue
                if isinstance(value, str):
                    values[name] = value
    except FileNotFoundError:
        return {}
    return values


def get_config() -> dict[str, str]:
    values = {k: os.getenv(k, "") for k in _REQUIRED}
    if sys.platform == "win32" and any(not value for value in values.values()):
        user_values = _get_windows_user_environment()
        values = {k: value or user_values.get(k, "") for k, value in values.items()}
    missing = [k for k, v in values.items() if not v]
    if missing:
        raise EnvironmentError(f"Missing required env vars: {', '.join(missing)}")
    return values
```

- [ ] **Step 4: Run config and full tests to verify GREEN**

Run:

```powershell
python -m pytest -v tests\test_config.py
python -m pytest -v
```

Expected: all config tests and the complete test suite pass.

### Task 2: Distribution Documentation and Publication

**Files:**
- Modify: `README.md`
- Modify: `SETUP.md`

- [ ] **Step 1: Update registration instructions**

Replace the `git+https` `uvx --from` source in both documents with:

```json
"args": ["--from", "mcp-azure-defender @ https://github.com/ricArdo1321/mcp-azure-defender/archive/refs/heads/main.zip", "mcp-azure-defender"],
"env": {}
```

Document that, on Windows, the MCP reads configured user environment values
from `HKCU\Environment` when Claude Desktop does not pass them to child
processes, and that the values do not belong in the JSON file.

- [ ] **Step 2: Verify, commit, and publish**

Run:

```powershell
python -m pytest -v
python -m pip wheel --no-deps --wheel-dir $env:TEMP\mcp-azure-defender-wheel-verify .
git diff --check
git add config.py tests\test_config.py README.md SETUP.md docs\superpowers\plans\2026-05-24-windows-user-env-fallback.md
git commit -m "fix: load Windows user config for Claude Desktop"
git push origin main
```

Expected: tests pass, wheel builds, formatting check succeeds, and GitHub
`main` receives the fallback implementation.

### Task 3: Remote Claude-Equivalent Verification

**Files:**
- Verify: `C:\Users\Ricardo\AppData\Roaming\Claude\claude_desktop_config.json`

- [ ] **Step 1: Start the remote package without inherited Azure config values**

Use the MCP client with the current Claude JSON entry and construct a child
environment that preserves `PATH` and Azure CLI access while removes:

```python
for name in (
    "AZURE_SUBSCRIPTION_ID",
    "AZURE_RESOURCE_GROUP",
    "SENTINEL_WORKSPACE_NAME",
    "LOG_ANALYTICS_WORKSPACE_ID",
):
    env.pop(name, None)
```

Call `run_kql_query_tool` with `print McpHealthCheck = 1` and
`defender_advanced_hunting_tool` with `DeviceInfo | take 0`.

Expected: the GitHub ZIP package lists all four tools; Sentinel succeeds by
loading user environment values from Windows, and Defender succeeds.
