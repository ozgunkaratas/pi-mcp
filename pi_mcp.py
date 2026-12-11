"""MCP server that gives coding agents a few narrow, safe tools for hellwalker (Raspberry Pi 3).

Every tool runs exactly one whitelisted action through the restricted SSH key `pi-agent`
(see ~/.ssh/config). The Pi enforces the whitelist itself with a forced command, so this
server can't do more on the Pi than /usr/local/bin/pi-agent allows, even if it is misused.

Transport: stdio (Claude Code starts this script as a subprocess).
Requires: Python 3.10+, `pip install "mcp>=2,<3"`, and a working `ssh pi-agent status`.
"""

import os
import subprocess

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

# The SSH alias from ~/.ssh/config; override with the PI_SSH_HOST environment variable.
SSH_HOST = os.environ.get("PI_SSH_HOST", "pi-agent")
SSH_TIMEOUT_S = 20

server = MCPServer(
    name="hellwalker",
    instructions=(
        "Tools for hellwalker, a Raspberry Pi 3 on the home LAN. "
        "Each tool runs one fixed, whitelisted action; there is no shell access."
    ),
)


def run_action(action: str) -> str:
    """Run one whitelisted action on the Pi and return its output as text."""
    cmd = [
        "ssh",
        "-n",                         # never read stdin: stdin carries the MCP protocol
        "-o", "BatchMode=yes",        # never prompt for a password or passphrase
        "-o", "ConnectTimeout=5",
        SSH_HOST,
        action,
    ]
    try:
        result = subprocess.run(
            cmd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=SSH_TIMEOUT_S,
        )
    except FileNotFoundError:
        return "error: ssh executable not found on this machine"
    except subprocess.TimeoutExpired:
        return f"error: no answer from {SSH_HOST} within {SSH_TIMEOUT_S} s"

    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip() or "no output"
        return f"error (exit code {result.returncode}): {detail}"
    return result.stdout.strip()


@server.tool(
    annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
)
def pi_status() -> str:
    """Report hellwalker's host name, uptime, CPU temperature, available memory (MB)
    and free disk space. Read-only; changes nothing on the Pi."""
    return run_action("status")


if __name__ == "__main__":
    server.run()  # stdio
