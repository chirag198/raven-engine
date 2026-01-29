import xml.etree.ElementTree as ET

from src.infra.pinger.summary import compute_summary

SERVICE_SEVERITY = {
    "ftp": "medium",
    "telnet": "high",
    "ssh": "low",
    "http": "medium",
    "https": "low",
    "mysql": "high",
    "postgresql": "high",
    "redis": "high",
    "mongodb": "high",
}


def infer_severity(service: str, port: int) -> str:
    if service in SERVICE_SEVERITY:
        return SERVICE_SEVERITY[service]
    if port > 1024:
        return "info"
    return "low"


def transform_nmap_xml(xml_output: str, target: str) -> dict:
    root = ET.fromstring(xml_output)

    scanner_vulns: list[dict] = []
    all_vulns: list[dict] = []

    for port in root.findall(".//port"):
        state = port.find("state")
        if state is None or state.attrib.get("state") != "open":
            continue

        port_id = int(port.attrib["portid"])
        service_el = port.find("service")

        service_name = (
            service_el.attrib.get("name", "unknown")
            if service_el is not None
            else "unknown"
        )
        product = service_el.attrib.get("product", "") if service_el is not None else ""
        version = service_el.attrib.get("version", "") if service_el is not None else ""

        severity = infer_severity(service_name, port_id)

        vuln = {
            "title": f"{service_name.upper()} Service Exposed",
            "description": f"{service_name.upper()} service detected on port {port_id}"
            + (f" ({product} {version})" if product else ""),
            "location": f"tcp://{target}:{port_id}",
            "recommendation": "Disable service if not required or restrict access using firewall rules",
            "severity": severity,
        }

        scanner_vulns.append(vuln)
        all_vulns.append(vuln)

        # Handle NSE scripts (only http-enum for now)
        for script in port.findall("script"):
            if script.attrib.get("id") == "http-enum":
                output = script.attrib.get("output", "")
                for line in output.splitlines():
                    path = line.strip().split(":")[0].strip()
                    if path.startswith("/"):
                        enum_vuln = {
                            "title": "Exposed Directory",
                            "description": f"Directory listing enabled at {path}",
                            "location": f"http://{target}{path}",
                            "recommendation": "Disable directory listing or restrict access",
                            "severity": "medium",
                        }
                        scanner_vulns.append(enum_vuln)
                        all_vulns.append(enum_vuln)

    return {
        "scanType": "system-full",
        "scanner_results": {
            "nmap": {
                "status": "success",
                "target": target,
                "vulnerabilities": scanner_vulns,
            }
        },
        "status": "done",
        "summary": compute_summary(all_vulns),
        "target": target,
        "vulnerabilities": all_vulns,
    }
