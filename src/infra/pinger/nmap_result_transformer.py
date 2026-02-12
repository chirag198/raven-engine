import xml.etree.ElementTree as ET

from src.infra.pinger.summary import compute_summary


def extract_target_facts(root: ET.Element, target: str) -> dict:
    """Extract target system facts from nmap XML output.
    
    Args:
        root: Parsed XML element tree root
        target: Target that was scanned
        
    Returns:
        Dictionary with target facts (firewall tools, OS, services)
    """
    open_ports = []
    running_services = []
    os_info = None
    
    # Extract open ports and services
    for port in root.findall(".//port"):
        state = port.find("state")
        if state is None or state.attrib.get("state") != "open":
            continue
            
        port_id = int(port.attrib["portid"])
        open_ports.append(port_id)
        
        service_el = port.find("service")
        if service_el is not None:
            service_name = service_el.attrib.get("name", "unknown")
            if service_name and service_name not in running_services:
                running_services.append(service_name)
    
    # Extract OS information if available
    os_elements = root.findall(".//os/osmatch")
    if os_elements:
        osmatch = os_elements[0]  # Take first (most likely) match
        os_info = osmatch.attrib.get("name", "unknown")
    
    # Determine firewall tools that would be available on Linux
    # (We detect based on OS info and assume standard tool availability)
    firewall_tools = ["iptables"]  # iptables is always available on Linux
    
    # If OS contains Debian/Ubuntu, ufw might be available
    if os_info and any(x in os_info.lower() for x in ["debian", "ubuntu"]):
        firewall_tools.append("ufw")
    
    # If RHEL/CentOS, firewalld might be available
    if os_info and any(x in os_info.lower() for x in ["rhel", "centos", "fedora"]):
        firewall_tools.append("firewalld")
    
    return {
        "os_type": "linux" if not os_info or "linux" in os_info.lower() else "unknown",
        "os_version": os_info,
        "firewall_tools": firewall_tools,
        "package_manager": "apt" if os_info and any(x in os_info.lower() for x in ["debian", "ubuntu"]) else "yum",
        "running_services": running_services,
        "open_ports": sorted(open_ports),
        "container": "docker" in os_info.lower() if os_info else False,
    }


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
    """Transform nmap XML output into vulnerability report format.
    
    Args:
        xml_output: nmap XML output as string
        target: Target that was scanned
        
    Returns:
        Dictionary with scan results or error info
    """
    # Handle error cases where xml_output is not XML
    if not xml_output or not xml_output.strip().startswith("<"):
        # nmap failed or produced no XML output
        error_msg = xml_output if xml_output else "No output from nmap"
        
        # Check for common error conditions
        if "nmap" in error_msg.lower() and ("not found" in error_msg.lower() or "error" in error_msg.lower()):
            return {
                "status": "error",
                "error": "nmap is not installed or not available in PATH",
                "message": "Install nmap: brew install nmap (macOS) or apt install nmap (Linux)",
                "target": target,
                "scanType": "system-full",
            }
        
        return {
            "status": "error",
            "error": "Invalid nmap output",
            "details": error_msg,
            "target": target,
            "scanType": "system-full",
        }
    
    try:
        root = ET.fromstring(xml_output)
    except ET.ParseError as e:
        return {
            "status": "error",
            "error": f"Failed to parse nmap XML: {str(e)}",
            "target": target,
            "scanType": "system-full",
        }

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
        "target_facts": extract_target_facts(root, target),
    }

