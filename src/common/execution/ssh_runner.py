"""Execute commands on remote hosts via SSH.

Provides run_on_remote_host() for SSH-based remote execution.
Requires paramiko library: pip install paramiko
"""

from src.common.execution.runner import RunResult
from src.utils.logger import get_logger

logger = get_logger(__name__)


def run_on_remote_host(
    host: str,
    command: str,
    username: str = "root",
    password: str | None = None,
    ssh_key_path: str | None = None,
    port: int = 22,
    timeout_seconds: int = 120,
) -> RunResult:
    """Execute a shell command on a remote host via SSH.

    Args:
        host: Hostname or IP address of the remote machine.
        command: Shell command to run.
        username: SSH username (default: root).
        password: SSH password (optional, prefer key-based auth).
        ssh_key_path: Path to SSH private key file (optional).
        port: SSH port (default: 22).
        timeout_seconds: Max time for the command to run.

    Returns:
        RunResult with stdout, stderr, returncode, and success.
    """
    try:
        import paramiko  # type: ignore
    except ImportError:
        logger.error("paramiko not installed. Install with: pip install paramiko")
        return RunResult(
            stdout="",
            stderr="paramiko library not installed",
            returncode=-1,
            success=False,
        )

    try:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        # Connect with key or password
        connect_kwargs = {
            "hostname": host,
            "port": port,
            "username": username,
            "timeout": timeout_seconds,
        }
        
        if ssh_key_path:
            connect_kwargs["key_filename"] = ssh_key_path
        elif password:
            connect_kwargs["password"] = password
        else:
            logger.error("Either ssh_key_path or password must be provided")
            return RunResult(
                stdout="",
                stderr="No authentication method provided",
                returncode=-1,
                success=False,
            )

        logger.info(f"Connecting to {username}@{host}:{port} via SSH")
        client.connect(**connect_kwargs)
        
        # Execute command
        logger.info(f"Executing command on {host}: {command}")
        stdin, stdout, stderr = client.exec_command(command, timeout=timeout_seconds)
        exit_code = stdout.channel.recv_exit_status()
        
        stdout_text = stdout.read().decode("utf-8", errors="replace")
        stderr_text = stderr.read().decode("utf-8", errors="replace")
        
        client.close()
        
        logger.info(f"Command completed on {host} with exit code {exit_code}")
        return RunResult(
            stdout=stdout_text,
            stderr=stderr_text,
            returncode=exit_code,
            success=exit_code == 0,
        )
        
    except paramiko.AuthenticationException:
        logger.error(f"SSH authentication failed for {username}@{host}")
        return RunResult(
            stdout="",
            stderr="SSH authentication failed",
            returncode=-1,
            success=False,
        )
    except paramiko.SSHException as ssh_err:
        logger.error(f"SSH error connecting to {host}: {ssh_err}")
        return RunResult(
            stdout="",
            stderr=f"SSH error: {ssh_err}",
            returncode=-1,
            success=False,
        )
    except Exception as e:
        logger.exception(f"Failed to execute command on remote host {host}")
        return RunResult(
            stdout="",
            stderr=str(e),
            returncode=-1,
            success=False,
        )
