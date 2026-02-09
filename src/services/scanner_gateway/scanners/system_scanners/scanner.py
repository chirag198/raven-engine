import logging
import subprocess

logger = logging.getLogger(__name__)


def run_nmap_scan(target: str, scan_type: str = "quick") -> str:
    """
    Execute nmap scan against target.
    
    Args:
        target: IP address, hostname, or network range to scan
        scan_type: Type of scan - 'quick', 'full', or 'vuln'
        
    Returns:
        nmap XML output as string, or error message if scan fails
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
            error_output = result.stderr or result.stdout or "Unknown error"
            logger.error(f"nmap returned non-zero exit code {result.returncode}: {error_output}")
            return f"Error: {error_output}"

    except FileNotFoundError:
        logger.error("nmap command not found - ensure nmap is installed and in PATH")
        return "Error: nmap is not installed or not in PATH. Install with: brew install nmap (macOS) or apt install nmap (Linux)"
    except subprocess.TimeoutExpired:
        logger.error(f"nmap scan timed out after 300 seconds for target {target}")
        return "Error: Scan timeout - target may be unreachable or too many ports to scan"
    except Exception as e:
        logger.error(f"nmap scan error: {str(e)}", exc_info=True)
        return f"Error: {str(e)}"
