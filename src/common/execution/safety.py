"""Safety checks for shell commands before execution.

Blocks dangerous operations (OS file deletion, firewall disable, etc.)
unless allow_dangerous_actions is set. Document in API/UI that
allow_dangerous_actions requires explicit user confirmation.
"""

import re

from src.utils.logger import get_logger

logger = get_logger(__name__)

# Patterns that are always blocked (dangerous without explicit permission)
BLOCKLIST_PATTERNS = [
    (re.compile(r"rm\s+-rf\s+/\s*"), "Recursive delete of root"),
    (re.compile(r"rm\s+-rf\s+/etc"), "Delete /etc"),
    (re.compile(r"rm\s+-rf\s+/usr"), "Delete /usr"),
    (re.compile(r"rm\s+-rf\s+/bin"), "Delete /bin"),
    (re.compile(r"rm\s+-rf\s+/sbin"), "Delete /sbin"),
    (re.compile(r"mkfs\.?\s"), "Format filesystem"),
    (re.compile(r"ufw\s+disable"), "Disable firewall (ufw)"),
    (re.compile(r"iptables\s+-F"), "Flush iptables"),
    (re.compile(r"iptables\s+--flush"), "Flush iptables"),
    (re.compile(r"systemctl\s+stop\s+ufw"), "Stop ufw service"),
    (re.compile(r":\s*\{\s*:\|:\s*\}&\s*"), "Fork bomb"),
    (re.compile(r"dd\s+if=.*of=/dev/sd"), "Raw write to block device"),
]

# If allow_dangerous_actions is True, these are still blocked (no override)
ALWAYS_BLOCK_PATTERNS = [
    (re.compile(r"rm\s+-rf\s+/\s*"), "Recursive delete of root"),
    (re.compile(r":\s*\{\s*:\|:\s*\}&\s*"), "Fork bomb"),
]


def is_command_allowed(cmd: str, allow_dangerous: bool = False) -> tuple[bool, str | None]:
    """Check if a command is allowed to execute.

    Args:
        cmd: Shell command string (will be normalized for checking).
        allow_dangerous: If True, allow commands that match BLOCKLIST_PATTERNS
            but not ALWAYS_BLOCK_PATTERNS. If False, block all dangerous commands.

    Returns:
        Tuple of (allowed: bool, reason: str | None).
        If allowed is False, reason describes why the command was blocked.
    """
    if not cmd or not cmd.strip():
        return False, "Empty command"

    normalized = " ".join(cmd.split()).strip()

    # Always block regardless of allow_dangerous
    for pattern, reason in ALWAYS_BLOCK_PATTERNS:
        if pattern.search(normalized):
            logger.warning("Blocked dangerous command (no override): %s", reason)
            return False, reason

    # Blocklist: block unless allow_dangerous
    for pattern, reason in BLOCKLIST_PATTERNS:
        if pattern.search(normalized):
            if allow_dangerous:
                logger.info("Dangerous command allowed by user consent: %s", reason)
                return True, None
            logger.warning("Blocked dangerous command: %s", reason)
            return False, reason

    return True, None
