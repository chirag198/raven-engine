def compute_summary(vulnerabilities):
    summary = {
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0,
        "info": 0,
        "total": 0
    }

    for vuln in vulnerabilities:
        severity = vuln.get("severity", "info")
        if severity in summary:
            summary[severity] += 1
            summary["total"] += 1

    return summary
