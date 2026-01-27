#!/usr/bin/env python3
"""
CodeQL Scanner Implementation
Handles CodeQL CLI operations and analysis
"""

import json
import logging
import os
import shutil
import subprocess
import tempfile
import threading
from collections.abc import Callable
from datetime import datetime

logger = logging.getLogger(__name__)


class CodeQLScanner:
    def __init__(self):
        self.codeql_home = "/opt/codeql"
        self.codeql_cli = f"{self.codeql_home}/codeql"
        self.queries_path = f"{self.codeql_home}/queries"
        self.workspace_dir = "/tmp/codeql-workspace"

        # Ensure workspace exists
        os.makedirs(self.workspace_dir, exist_ok=True)

        # Language detection mappings
        self.language_extensions = {
            "javascript": [".js", ".jsx", ".ts", ".tsx", ".vue"],
            "python": [".py", ".pyx", ".pyi"],
            "java": [".java", ".jsp"],
            "cpp": [".cpp", ".cxx", ".cc", ".c", ".h", ".hpp"],
            "csharp": [".cs", ".cshtml", ".razor"],
            "go": [".go"],
            "ruby": [".rb", ".erb"],
            "swift": [".swift"],
            "kotlin": [".kt", ".kts"],
        }

    def check_codeql_availability(self) -> bool:
        """Check if CodeQL CLI is available and working"""
        try:
            result = subprocess.run(
                [self.codeql_cli, "version"], capture_output=True, text=True, timeout=10
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"CodeQL availability check failed: {e}")
            return False

    def detect_primary_language(self, repo_url: str) -> str:
        """Detect primary programming language of repository"""
        try:
            # Clone repository temporarily for analysis
            temp_dir = tempfile.mkdtemp()
            clone_cmd = ["git", "clone", "--depth", "1", repo_url, temp_dir]

            result = subprocess.run(
                clone_cmd, capture_output=True, text=True, timeout=60
            )
            if result.returncode != 0:
                return "auto"

            # Count file extensions
            extension_counts = {}
            for root, dirs, files in os.walk(temp_dir):
                # Skip common non-source directories
                dirs[:] = [
                    d
                    for d in dirs
                    if not d.startswith(".")
                    and d not in ["node_modules", "vendor", "target", "build"]
                ]

                for file in files:
                    if file.startswith("."):
                        continue

                    ext = os.path.splitext(file)[1].lower()
                    extension_counts[ext] = extension_counts.get(ext, 0) + 1

            # Find dominant language
            max_count = 0
            detected_language = "auto"

            for language, extensions in self.language_extensions.items():
                total_count = sum(extension_counts.get(ext, 0) for ext in extensions)
                if total_count > max_count:
                    max_count = total_count
                    detected_language = language

            # Cleanup
            shutil.rmtree(temp_dir, ignore_errors=True)

            return detected_language if max_count > 0 else "auto"

        except Exception as e:
            logger.error(f"Language detection failed: {e}")
            return "auto"

    def start_scan_async(
        self,
        scan_id: str,
        repo_url: str,
        language: str,
        scan_type: str,
        update_callback: Callable,
    ):
        """Start CodeQL scan in background thread"""

        def scan_worker():
            try:
                self.perform_codeql_scan(
                    scan_id, repo_url, language, scan_type, update_callback
                )
            except Exception as e:
                logger.error(f"Scan {scan_id} failed: {e}")
                update_callback(
                    scan_id, {"status": "failed", "error": str(e), "progress": 0}
                )

        thread = threading.Thread(target=scan_worker)
        thread.daemon = True
        thread.start()

    def perform_codeql_scan(
        self,
        scan_id: str,
        repo_url: str,
        language: str,
        scan_type: str,
        update_callback: Callable,
    ):
        """Perform the actual CodeQL scan"""

        scan_dir = os.path.join(self.workspace_dir, scan_id)
        repo_dir = os.path.join(scan_dir, "repository")
        db_dir = os.path.join(scan_dir, "database")
        results_dir = os.path.join(scan_dir, "results")

        try:
            # Create scan directories
            os.makedirs(scan_dir, exist_ok=True)
            os.makedirs(results_dir, exist_ok=True)

            # Step 1: Clone repository
            update_callback(
                scan_id,
                {
                    "status": "cloning",
                    "progress": 10,
                    "logs": [
                        {
                            "timestamp": datetime.utcnow().isoformat(),
                            "message": "Cloning repository...",
                        }
                    ],
                },
            )

            clone_result = self.clone_repository(repo_url, repo_dir)
            if not clone_result["success"]:
                raise Exception(f"Repository clone failed: {clone_result['error']}")

            # Auto-detect language if needed
            if language == "auto":
                language = self.detect_language_from_files(repo_dir)

            # Step 2: Create CodeQL database
            update_callback(
                scan_id,
                {
                    "status": "analyzing",
                    "progress": 30,
                    "logs": [
                        {
                            "timestamp": datetime.utcnow().isoformat(),
                            "message": f"Creating CodeQL database for {language}...",
                        }
                    ],
                },
            )

            db_result = self.create_codeql_database(repo_dir, db_dir, language)
            if not db_result["success"]:
                raise Exception(f"Database creation failed: {db_result['error']}")

            # Step 3: Run queries
            update_callback(
                scan_id,
                {
                    "status": "querying",
                    "progress": 60,
                    "logs": [
                        {
                            "timestamp": datetime.utcnow().isoformat(),
                            "message": "Running CodeQL queries...",
                        }
                    ],
                },
            )

            query_result = self.run_codeql_queries(
                db_dir, language, scan_type, results_dir
            )
            if not query_result["success"]:
                raise Exception(f"Query execution failed: {query_result['error']}")

            # Step 4: Process results
            update_callback(
                scan_id,
                {
                    "status": "processing",
                    "progress": 80,
                    "logs": [
                        {
                            "timestamp": datetime.utcnow().isoformat(),
                            "message": "Processing scan results...",
                        }
                    ],
                },
            )

            processed_results = self.process_scan_results(
                results_dir, repo_url, language
            )

            # Step 5: Complete scan
            update_callback(
                scan_id,
                {
                    "status": "completed",
                    "progress": 100,
                    "results": processed_results,
                    "completed_at": datetime.utcnow().isoformat(),
                    "logs": [
                        {
                            "timestamp": datetime.utcnow().isoformat(),
                            "message": "Scan completed successfully!",
                        }
                    ],
                },
            )

        except Exception as e:
            logger.error(f"CodeQL scan {scan_id} failed: {e}")
            update_callback(
                scan_id,
                {
                    "status": "failed",
                    "progress": 0,
                    "error": str(e),
                    "logs": [
                        {
                            "timestamp": datetime.utcnow().isoformat(),
                            "message": f"Scan failed: {str(e)}",
                        }
                    ],
                },
            )
        finally:
            # Cleanup temporary files (keep results)
            if os.path.exists(repo_dir):
                shutil.rmtree(repo_dir, ignore_errors=True)
            if os.path.exists(db_dir):
                shutil.rmtree(db_dir, ignore_errors=True)

    def clone_repository(self, repo_url: str, target_dir: str) -> dict:
        """Clone Git repository"""
        try:
            cmd = ["git", "clone", "--depth", "1", repo_url, target_dir]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

            if result.returncode == 0:
                return {"success": True}
            else:
                return {"success": False, "error": result.stderr}

        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Clone operation timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def detect_language_from_files(self, repo_dir: str) -> str:
        """Detect language from repository files"""
        try:
            extension_counts = {}

            for root, dirs, files in os.walk(repo_dir):
                dirs[:] = [
                    d
                    for d in dirs
                    if not d.startswith(".") and d not in ["node_modules", "vendor"]
                ]

                for file in files:
                    if file.startswith("."):
                        continue
                    ext = os.path.splitext(file)[1].lower()
                    extension_counts[ext] = extension_counts.get(ext, 0) + 1

            # Find most common supported language
            max_count = 0
            detected_language = "javascript"  # Default fallback

            for language, extensions in self.language_extensions.items():
                total_count = sum(extension_counts.get(ext, 0) for ext in extensions)
                if total_count > max_count:
                    max_count = total_count
                    detected_language = language

            return detected_language

        except Exception as e:
            logger.error(f"Language detection from files failed: {e}")
            return "javascript"  # Safe default

    def create_codeql_database(
        self, source_dir: str, db_dir: str, language: str
    ) -> dict:
        """Create CodeQL database"""
        try:
            cmd = [
                self.codeql_cli,
                "database",
                "create",
                db_dir,
                "--language",
                language,
                "--source-root",
                source_dir,
                "--overwrite",
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)

            if result.returncode == 0:
                return {"success": True}
            else:
                return {"success": False, "error": result.stderr}

        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Database creation timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def run_codeql_queries(
        self, db_dir: str, language: str, scan_type: str, results_dir: str
    ) -> dict:
        """Run CodeQL queries against database"""
        try:
            # Select appropriate query suite
            query_suites = {
                "security": f"{language}-security-extended.qls",
                "quality": f"{language}-code-scanning.qls",
                "full": f"{language}-security-and-quality.qls",
            }

            query_suite = query_suites.get(
                scan_type, f"{language}-security-extended.qls"
            )
            results_file = os.path.join(results_dir, "results.sarif")

            cmd = [
                self.codeql_cli,
                "database",
                "analyze",
                db_dir,
                query_suite,
                "--format=sarif-latest",
                f"--output={results_file}",
                "--download",  # Download missing query packs
            ]

            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=1800
            )  # 30 minutes

            if result.returncode == 0:
                return {"success": True, "results_file": results_file}
            else:
                return {"success": False, "error": result.stderr}

        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Query execution timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def process_scan_results(
        self, results_dir: str, repo_url: str, language: str
    ) -> dict:
        """Process and format scan results"""
        try:
            results_file = os.path.join(results_dir, "results.sarif")

            if not os.path.exists(results_file):
                return {
                    "summary": {
                        "total": 0,
                        "critical": 0,
                        "high": 0,
                        "medium": 0,
                        "low": 0,
                        "info": 0,
                    },
                    "findings": [],
                    "metadata": {"repo_url": repo_url, "language": language},
                }

            with open(results_file) as f:
                sarif_data = json.load(f)

            findings = []
            summary = {
                "total": 0,
                "critical": 0,
                "high": 0,
                "medium": 0,
                "low": 0,
                "info": 0,
            }

            # Process SARIF results
            for run in sarif_data.get("runs", []):
                for result in run.get("results", []):
                    # Extract finding information
                    rule_id = result.get("ruleId", "unknown")
                    message = result.get("message", {}).get("text", "No description")

                    # Get severity from rule metadata
                    severity = self.get_severity_from_rule(run, rule_id)

                    # Get location information
                    locations = result.get("locations", [])
                    for location in locations:
                        physical_location = location.get("physicalLocation", {})
                        artifact_location = physical_location.get(
                            "artifactLocation", {}
                        )
                        region = physical_location.get("region", {})

                        finding = {
                            "rule_id": rule_id,
                            "message": message,
                            "severity": severity,
                            "file_path": artifact_location.get("uri", "unknown"),
                            "start_line": region.get("startLine", 0),
                            "end_line": region.get("endLine", 0),
                            "start_column": region.get("startColumn", 0),
                            "end_column": region.get("endColumn", 0),
                        }

                        findings.append(finding)
                        summary["total"] += 1
                        summary[severity] += 1

            return {
                "summary": summary,
                "findings": findings,
                "metadata": {
                    "repo_url": repo_url,
                    "language": language,
                    "scan_date": datetime.utcnow().isoformat(),
                    "total_files_scanned": len(set(f["file_path"] for f in findings)),
                },
            }

        except Exception as e:
            logger.error(f"Results processing failed: {e}")
            return {
                "summary": {
                    "total": 0,
                    "critical": 0,
                    "high": 0,
                    "medium": 0,
                    "low": 0,
                    "info": 0,
                },
                "findings": [],
                "metadata": {
                    "repo_url": repo_url,
                    "language": language,
                    "error": str(e),
                },
            }

    def get_severity_from_rule(self, run_data: dict, rule_id: str) -> str:
        """Extract severity level from SARIF rule metadata"""
        try:
            # Look for rule in tool rules
            tool = run_data.get("tool", {})
            driver = tool.get("driver", {})
            rules = driver.get("rules", [])

            for rule in rules:
                if rule.get("id") == rule_id:
                    # Check for security severity
                    properties = rule.get("properties", {})
                    security_severity = properties.get("security-severity")

                    if security_severity:
                        score = float(security_severity)
                        if score >= 9.0:
                            return "critical"
                        elif score >= 7.0:
                            return "high"
                        elif score >= 4.0:
                            return "medium"
                        elif score >= 1.0:
                            return "low"
                        else:
                            return "info"

                    # Fallback to default level
                    default_level = rule.get("defaultConfiguration", {}).get(
                        "level", "note"
                    )
                    severity_map = {
                        "error": "high",
                        "warning": "medium",
                        "note": "low",
                        "info": "info",
                    }
                    return severity_map.get(default_level, "medium")

            # Default if rule not found
            return "medium"

        except Exception as e:
            logger.error(f"Severity extraction failed: {e}")
            return "medium"

    def generate_report(self, scan_id: str, scan_data: dict) -> str:
        """Generate detailed scan report"""
        try:
            report_path = os.path.join(self.workspace_dir, f"{scan_id}_report.json")

            report = {
                "scan_id": scan_id,
                "scan_metadata": {
                    "repo_url": scan_data.get("repo_url"),
                    "language": scan_data.get("language"),
                    "scan_type": scan_data.get("scan_type"),
                    "created_at": scan_data.get("created_at"),
                    "completed_at": scan_data.get("completed_at"),
                },
                "results": scan_data.get("results", {}),
                "logs": scan_data.get("logs", []),
            }

            with open(report_path, "w") as f:
                json.dump(report, f, indent=2)

            return report_path

        except Exception as e:
            logger.error(f"Report generation failed: {e}")
            raise

    def cleanup_scan(self, scan_id: str):
        """Clean up scan files and directories"""
        try:
            scan_dir = os.path.join(self.workspace_dir, scan_id)
            if os.path.exists(scan_dir):
                shutil.rmtree(scan_dir)

            report_file = os.path.join(self.workspace_dir, f"{scan_id}_report.json")
            if os.path.exists(report_file):
                os.remove(report_file)

        except Exception as e:
            logger.error(f"Cleanup failed for scan {scan_id}: {e}")
