import logging
import subprocess

logger = logging.getLogger(__name__)


def run_nmap_scan(target: str, scan_type: str = "quick") -> str:
    """
    Execute nmap scan against target
    """

    scan_commands = {
        "quick": ["nmap", "-F", "-T4", target],
        "full": [
            "nmap",
            "-p-",
            "-sS",
            "-sV",
            "-O",
            "--script",
            "vuln",
            "--open",
            "-T4",
            "-oX",
            "-",
            target,
        ],
        "vuln": ["nmap", "-sV", "-sC", target],
    }

    command = scan_commands.get(scan_type, scan_commands["quick"])

    logger.info(f"Executing: {' '.join(command)}")

    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=300)

        if result.returncode == 0:
            return result.stdout
        else:
            return f"Scan failed:\n{result.stderr}"

    except subprocess.TimeoutExpired:
        return "Scan timeout - target may be unreachable"
    except Exception as e:
        logger.error(f"Scan error: {str(e)}")
        return f"Error: {str(e)}"
