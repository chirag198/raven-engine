"""CodeQL runner: create database and run analysis to produce SARIF.

Assumes CodeQL CLI is on PATH or CODEQL_CLI_PATH. For Docker, run in a container
that has CodeQL CLI installed. Input: source path. Output: SARIF path or parsed results.
"""

import json
import os
import subprocess
from pathlib import Path

from src.utils.logger import get_logger

logger = get_logger(__name__)


def get_codeql_cli() -> str:
    """Return path to codeql CLI (env CODEQL_CLI_PATH or 'codeql')."""
    return os.getenv("CODEQL_CLI_PATH", "codeql")


def run_codeql_db_create(
    source_root: str,
    language: str = "python",
    db_path: str | None = None,
    timeout_seconds: int = 600,
) -> str:
    """Create a CodeQL database for the given source. Returns path to db."""
    cli = get_codeql_cli()
    if db_path is None:
        db_path = str(Path(source_root) / ".codeql" / "db")
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        cli, "database", "create",
        db_path,
        "--source-root", source_root,
        f"--language={language}",
        "--overwrite",
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=timeout_seconds)
    except subprocess.CalledProcessError as e:
        logger.error("CodeQL database create failed: %s %s", e.stderr, e.stdout)
        raise RuntimeError(f"CodeQL database create failed: {e.stderr or e.stdout}") from e
    except FileNotFoundError:
        raise RuntimeError(
            "CodeQL CLI not found. Set CODEQL_CLI_PATH or install CodeQL and add to PATH."
        ) from None
    return db_path


def run_codeql_analyze(
    db_path: str,
    output_sarif: str,
    format: str = "sarif-latest",
    timeout_seconds: int = 600,
) -> str:
    """Run CodeQL analysis on database. Output SARIF to output_sarif. Returns path."""
    cli = get_codeql_cli()
    cmd = [
        cli, "database", "analyze",
        db_path,
        f"--format={format}",
        f"--output={output_sarif}",
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=timeout_seconds)
    except subprocess.CalledProcessError as e:
        logger.error("CodeQL analyze failed: %s %s", e.stderr, e.stdout)
        raise RuntimeError(f"CodeQL analyze failed: {e.stderr or e.stdout}") from e
    return output_sarif


def parse_sarif_to_vulnerabilities(sarif_path: str) -> list[dict]:
    """Parse SARIF file and return list of vulnerability dicts (file, line, rule, message)."""
    try:
        with open(sarif_path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        logger.warning("Failed to parse SARIF %s: %s", sarif_path, e)
        return []

    vulns = []
    for run in data.get("runs", []):
        results = run.get("results", [])
        rules = {r.get("id"): r for r in run.get("tool", {}).get("driver", {}).get("rules", [])}
        for r in results:
            loc = r.get("locations", [{}])[0].get("physicalLocation", {})
            art = loc.get("artifactLocation", {})
            region = loc.get("region", {})
            rule_id = r.get("ruleId", "")
            rule_meta = rules.get(rule_id, {})
            vulns.append({
                "rule_id": rule_id,
                "message": r.get("message", {}).get("text", r.get("message", "")),
                "file": art.get("uri", ""),
                "line": region.get("startLine"),
                "severity": rule_meta.get("properties", {}).get("security-severity", "unknown"),
                "name": rule_meta.get("name", rule_id),
            })
    return vulns


def run_codeql_scan(
    source_path: str,
    language: str = "python",
    output_dir: str | None = None,
) -> tuple[str, list[dict]]:
    """Create DB, analyze, return (sarif_path, vulnerabilities list)."""
    source_path = str(Path(source_path).resolve())
    if output_dir is None:
        output_dir = str(Path(source_path) / ".codeql" / "out")
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    db_path = run_codeql_db_create(source_path, language=language)
    sarif_path = str(Path(output_dir) / "results.sarif")
    run_codeql_analyze(db_path, sarif_path)
    vulns = parse_sarif_to_vulnerabilities(sarif_path)
    return sarif_path, vulns
