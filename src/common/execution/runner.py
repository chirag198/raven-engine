"""Run shell commands inside a target container via docker exec."""

import subprocess
import threading
from dataclasses import dataclass

from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class RunResult:
    """Result of running a single command in the container."""

    stdout: str
    stderr: str
    returncode: int
    success: bool


def run_in_container(
    container_name: str,
    command: str,
    timeout_seconds: int = 120,
) -> RunResult:
    """Execute a shell command inside a Docker container.

    Uses `docker exec` with /bin/sh -c. The backend (or executor service)
    must have access to the Docker socket or docker CLI.

    Args:
        container_name: Name or ID of the container (e.g. raven-target).
        command: Shell command to run (e.g. "ufw deny 21").
        timeout_seconds: Max time for the command to run.

    Returns:
        RunResult with stdout, stderr, returncode, and success.
    """
    # Prefer Docker SDK if available to avoid relying on docker CLI inside the container.
    try:
        import docker  # type: ignore

        result: dict[str, str | int] = {}
        error: dict[str, Exception] = {}

        def _exec_with_sdk() -> None:
            try:
                client = docker.from_env()
                container = client.containers.get(container_name)
                exec_result = container.exec_run(
                    ["/bin/sh", "-c", command],
                    demux=True,
                    user="root",
                )
                exit_code = exec_result.exit_code
                stdout_bytes, stderr_bytes = exec_result.output or (b"", b"")
                result["stdout"] = (stdout_bytes or b"").decode("utf-8", errors="replace")
                result["stderr"] = (stderr_bytes or b"").decode("utf-8", errors="replace")
                result["returncode"] = exit_code
            except Exception as exc:  # noqa: BLE001
                error["error"] = exc

        thread = threading.Thread(target=_exec_with_sdk, daemon=True)
        thread.start()
        thread.join(timeout_seconds)

        if thread.is_alive():
            logger.error("Command timed out in container %s: %s", container_name, command)
            return RunResult(
                stdout="",
                stderr="Command timed out",
                returncode=-1,
                success=False,
            )

        if error.get("error"):
            raise error["error"]

        return RunResult(
            stdout=str(result.get("stdout", "")),
            stderr=str(result.get("stderr", "")),
            returncode=int(result.get("returncode", -1)),
            success=int(result.get("returncode", -1)) == 0,
        )
    except Exception as sdk_error:  # noqa: BLE001
        logger.warning("Docker SDK unavailable or failed; falling back to CLI: %s", sdk_error)

    try:
        proc = subprocess.run(
            [
                "docker",
                "exec",
                "-u",
                "root",
                container_name,
                "/bin/sh",
                "-c",
                command,
            ],
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
        success = proc.returncode == 0
        return RunResult(
            stdout=proc.stdout or "",
            stderr=proc.stderr or "",
            returncode=proc.returncode,
            success=success,
        )
    except subprocess.TimeoutExpired:
        logger.error("Command timed out in container %s: %s", container_name, command)
        return RunResult(
            stdout="",
            stderr="Command timed out",
            returncode=-1,
            success=False,
        )
    except FileNotFoundError:
        logger.error("docker not found in PATH")
        return RunResult(
            stdout="",
            stderr="docker not found. Ensure Docker is installed and in PATH.",
            returncode=-1,
            success=False,
        )
    except Exception as e:
        logger.exception("Failed to run command in container")
        return RunResult(
            stdout="",
            stderr=str(e),
            returncode=-1,
            success=False,
        )
