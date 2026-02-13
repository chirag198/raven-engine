"""Execution agent: run remediation commands on target container with rollback support."""

from dataclasses import dataclass, field

from src.common.execution.runner import run_in_container
from src.common.execution.safety import is_command_allowed
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Default container name (override via env in production)
DEFAULT_TARGET_CONTAINER = "raven-target"

DRY_RUN_DISCLAIMER = (
    "Dry run: if these commands were executed, the following would happen. "
    "Container state may have changed (raven-target is a throwaway testing container)."
)


@dataclass
class CommandSpec:
    """Single command with optional rollback."""

    cmd: str
    rollback_cmd: str | None = None
    description: str | None = None


@dataclass
class ExecutionResult:
    """Result of run_commands (live or dry run)."""

    output_per_command: list[dict]
    success: bool
    rollback_performed: bool = False
    rollback_output: list[dict] = field(default_factory=list)
    message: str | None = None


class ExecutionAgent:
    """Runs remediation commands in a target container with safety checks and rollback."""

    def __init__(
        self,
        container_name: str | None = None,
        command_timeout_seconds: int = 120,
    ):
        self.container_name = container_name or DEFAULT_TARGET_CONTAINER
        self.command_timeout_seconds = command_timeout_seconds

    def run_commands(
        self,
        commands: list[dict],
        dry_run: bool = False,
        allow_dangerous: bool = False,
    ) -> ExecutionResult:
        """Execute a list of commands in the target container.

        Each command dict may have: cmd (required), rollback_cmd (optional), description (optional).
        - If dry_run: run commands, capture stdout/stderr, return with disclaimer; no rollback.
        - If live: run in order; on first failure or unexpected output, roll back all previous.
        - User can request rollback separately after success (caller stores rollback steps).

        Args:
            commands: List of {"cmd": str, "rollback_cmd": str | None, "description": str | None}.
            dry_run: If True, run commands and return output with dry-run disclaimer; no rollback.
            allow_dangerous: If True, allow commands that match safety blocklist (except always-block).

        Returns:
            ExecutionResult with output_per_command, success, rollback_performed, rollback_output, message.
        """
        output_per_command: list[dict] = []
        executed_with_rollback: list[CommandSpec] = []

        for i, raw in enumerate(commands):
            cmd = raw.get("cmd") if isinstance(raw, dict) else None
            if not cmd or not str(cmd).strip():
                output_per_command.append({
                    "index": i,
                    "cmd": cmd,
                    "stdout": "",
                    "stderr": "Empty or missing command",
                    "success": False,
                    "skipped": True,
                })
                if not dry_run:
                    # All-or-nothing: treat skip as failure and rollback
                    return self._rollback_and_return(
                        executed_with_rollback,
                        output_per_command,
                        "Empty or missing command",
                    )
                continue

            allowed, reason = is_command_allowed(str(cmd), allow_dangerous)
            if not allowed:
                output_per_command.append({
                    "index": i,
                    "cmd": cmd,
                    "stdout": "",
                    "stderr": reason or "Command blocked by safety policy",
                    "success": False,
                    "blocked": True,
                })
                if not dry_run:
                    return self._rollback_and_return(
                        executed_with_rollback,
                        output_per_command,
                        reason or "Command blocked by safety policy",
                    )
                continue

            result = run_in_container(
                self.container_name,
                str(cmd),
                timeout_seconds=self.command_timeout_seconds,
            )

            out_entry = {
                "index": i,
                "cmd": cmd,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode,
                "success": result.success,
            }
            if isinstance(raw, dict) and raw.get("description"):
                out_entry["description"] = raw["description"]
            output_per_command.append(out_entry)

            if dry_run:
                continue

            spec = CommandSpec(
                cmd=str(cmd),
                rollback_cmd=raw.get("rollback_cmd") if isinstance(raw, dict) else None,
                description=raw.get("description") if isinstance(raw, dict) else None,
            )
            executed_with_rollback.append(spec)

            if not result.success:
                return self._rollback_and_return(
                    executed_with_rollback,
                    output_per_command,
                    f"Command failed with returncode {result.returncode}: {result.stderr or result.stdout}",
                )

        if dry_run:
            return ExecutionResult(
                output_per_command=output_per_command,
                success=True,
                rollback_performed=False,
                rollback_output=[],
                message=DRY_RUN_DISCLAIMER,
            )

        return ExecutionResult(
            output_per_command=output_per_command,
            success=True,
            rollback_performed=False,
            rollback_output=[],
            message=None,
        )

    def _rollback_and_return(
        self,
        executed_with_rollback: list[CommandSpec],
        output_per_command: list[dict],
        failure_reason: str,
    ) -> ExecutionResult:
        """Run rollback commands in reverse order and return failure result."""
        rollback_output: list[dict] = []
        for i, spec in enumerate(reversed(executed_with_rollback)):
            if not spec.rollback_cmd or not spec.rollback_cmd.strip():
                rollback_output.append({
                    "index": len(executed_with_rollback) - 1 - i,
                    "rollback_cmd": None,
                    "stdout": "",
                    "stderr": "No rollback command defined",
                    "success": False,
                })
                continue
            result = run_in_container(
                self.container_name,
                spec.rollback_cmd,
                timeout_seconds=self.command_timeout_seconds,
            )
            rollback_output.append({
                "index": len(executed_with_rollback) - 1 - i,
                "rollback_cmd": spec.rollback_cmd,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode,
                "success": result.success,
            })

        return ExecutionResult(
            output_per_command=output_per_command,
            success=False,
            rollback_performed=True,
            rollback_output=rollback_output,
            message=f"Rollback performed after failure: {failure_reason}",
        )

    def run_rollback_only(
        self,
        commands: list[dict],
        allow_dangerous: bool = False,
    ) -> ExecutionResult:
        """Run only the rollback commands in reverse order (e.g. user-triggered rollback).

        Args:
            commands: Same format as run_commands; only rollback_cmd values are executed.
            allow_dangerous: Whether to allow dangerous rollback commands.

        Returns:
            ExecutionResult with rollback_output populated, output_per_command empty.
        """
        rollback_output: list[dict] = []
        specs = []
        for raw in commands:
            if not isinstance(raw, dict):
                continue
            rc = raw.get("rollback_cmd")
            if not rc or not str(rc).strip():
                continue
            allowed, reason = is_command_allowed(str(rc), allow_dangerous)
            if not allowed:
                rollback_output.append({
                    "rollback_cmd": rc,
                    "stdout": "",
                    "stderr": reason or "Blocked",
                    "success": False,
                    "blocked": True,
                })
                continue
            specs.append((rc, raw.get("description")))
        # Execute in reverse order (last executed command rolls back first)
        for idx, (rc, desc) in enumerate(reversed(specs)):
            result = run_in_container(
                self.container_name,
                rc,
                timeout_seconds=self.command_timeout_seconds,
            )
            rollback_output.append({
                "index": idx,
                "rollback_cmd": rc,
                "description": desc,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode,
                "success": result.success,
            })
        return ExecutionResult(
            output_per_command=[],
            success=all(r.get("success", False) for r in rollback_output),
            rollback_performed=True,
            rollback_output=rollback_output,
            message="User-requested rollback completed",
        )
