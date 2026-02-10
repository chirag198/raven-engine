"""Generate executable shell commands (with rollback) from remediation recommendations.

Uses LLM to convert recommendations/actions_taken into a list of
{cmd, rollback_cmd, description} for the execution agent.
"""

import json
import re
from typing import Any

from src.common.model_client.factory import get_language_model_client
from src.utils.logger import get_logger

logger = get_logger(__name__)

SYSTEM_COMMANDS_PROMPT = """You are a system hardening expert. Given remediation recommendations for a Linux target, output a JSON array of commands to run.

Rules:
- Prefer a single command per fix when possible.
- Each item must have: "cmd" (shell command to run), "rollback_cmd" (command to undo it), "description" (short human-readable reason).
- Use the target's available firewall tool (iptables, ufw, or firewalld as indicated).
- Use systemctl to stop services if needed (e.g. "systemctl stop vsftpd", rollback "systemctl start vsftpd").
- Target is a Debian/Ubuntu-like container running as root. Do NOT use sudo in commands - execute directly.
- Do NOT suggest rm -rf /, mkfs, or disabling the entire firewall unless explicitly required.
- Output ONLY a valid JSON array, no markdown or extra text.

Target system facts:
{target_facts}

Recommendations and actions:
{context}

Output the JSON array of command objects:"""


async def generate_commands_from_remediation(
    recommendations: list[Any],
    actions_taken: list[Any],
    target: str = "Linux",
    nmap_results: dict[str, Any] | None = None,
    target_facts: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Convert remediation output into executable commands with rollback.

    Args:
        recommendations: List of recommendation dicts from VulnerabilityRemediator.
        actions_taken: List of actions_taken from VulnerabilityRemediator.
        target: Target description (e.g. hostname or "Linux").
        nmap_results: Optional nmap results for context.
        target_facts: Optional target system facts (OS, firewall tools, services).

    Returns:
        List of {"cmd": str, "rollback_cmd": str, "description": str}.
        Empty list if LLM unavailable or parsing fails.
    """
    context_parts = [
        f"Target: {target}",
        f"Recommendations: {json.dumps(recommendations, default=str)[:2000]}",
        f"Actions taken (high-level): {json.dumps(actions_taken, default=str)[:2000]}",
    ]
    if nmap_results:
        context_parts.append(f"Nmap context: {json.dumps(nmap_results, default=str)[:1000]}")
    context = "\n".join(context_parts)

    # Format target facts for the prompt
    target_facts_str = ""
    if target_facts:
        target_facts_str = json.dumps(target_facts, default=str)[:1000]

    llm = get_language_model_client()
    if not llm:
        logger.warning("No LLM available for command generation; returning empty commands")
        return []

    try:
        prompt = SYSTEM_COMMANDS_PROMPT.format(context=context, target_facts=target_facts_str)
        response = await llm.ainvoke(prompt) if hasattr(llm, "ainvoke") else None
        if response is None:
            response = llm.invoke(prompt) if hasattr(llm, "invoke") else None
        if not response:
            return []

        text = response.content if hasattr(response, "content") else str(response)
        # Strip markdown code block if present
        text = re.sub(r"^```(?:json)?\s*", "", text.strip())
        text = re.sub(r"\s*```\s*$", "", text.strip())
        data = json.loads(text)
        if not isinstance(data, list):
            return []
        commands = []
        for item in data:
            if not isinstance(item, dict):
                continue
            cmd = item.get("cmd")
            if not cmd or not str(cmd).strip():
                continue
            commands.append({
                "cmd": str(cmd).strip(),
                "rollback_cmd": (item.get("rollback_cmd") or "").strip() or None,
                "description": (item.get("description") or "").strip() or None,
            })
        return commands
    except json.JSONDecodeError as e:
        logger.warning("Command generator: LLM output was not valid JSON: %s", e)
        return []
    except Exception as e:
        logger.exception("Command generation failed: %s", e)
        return []
