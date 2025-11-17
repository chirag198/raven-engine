"""Enums for agent management."""

from enum import Enum


class AgentName(str, Enum):
    """Available agent names in the mitigation pipeline."""

    def __str__(self):
        return self.value

    # Agents
    PRE_PROCESSOR = "pre_processor"
    TEST_GENERATOR = "test_generator"
    TEST_OPTIMIZER = "test_optimizer"
    TEST_EXECUTOR = "test_executor"
    VULNERABILITY_REMEDIATOR = "vulnerability_remediator"


class WorkflowName(str, Enum):
    """Available workflow names in the system."""

    def __str__(self):
        return self.value

    # Workflows
    TEST_ENGINEER = "test_engineer"
    VULNERABILITY_REMEDIATION = "vulnerability_remediation"
