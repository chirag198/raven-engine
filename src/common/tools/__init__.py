"""Tool registry system supporting config-based and plugin-based tools.

Enables both configuration-defined tools (e.g., nmap path from settings)
and plugin-based tools (e.g., custom Python classes).

Usage:
    # Get config-based tool
    registry = ToolRegistry()
    tool_config = registry.get_tool_config("nmap")
    
    # Register plugin-based tool
    registry.register_plugin_tool(MyCustomTool)
    plugin = registry.get_plugin_tool("my-custom-tool")
"""

from abc import ABC, abstractmethod
from typing import Any, Type

from settings import Settings


class BaseTool(ABC):
    """Base interface for plugin-based tools.
    
    Allows tools to be implemented as Python classes and dynamically
    registered instead of being config-only.
    
    Phase 1-4: Optional - tools can be config-only
    Phase 5+: Tools can adopt this interface for complex integrations
    """

    @property
    @abstractmethod
    def tool_name(self) -> str:
        """Unique identifier for this tool (e.g., 'nmap', 'custom-analyzer')."""
        pass

    @property
    @abstractmethod
    def tool_type(self) -> str:
        """Tool category (e.g., 'scanner', 'analyzer', 'remediator')."""
        pass

    @property
    @abstractmethod
    def tool_version(self) -> str:
        """Tool version (e.g., '1.0', '2.0-beta')."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if tool is available (executable exists, service up, etc.)."""
        pass

    @abstractmethod
    async def execute(self, target: str, **kwargs: Any) -> dict[str, Any]:
        """Execute the tool against a target.
        
        Args:
            target: What to scan/analyze (IP, URL, file path, etc.)
            **kwargs: Tool-specific options
            
        Returns:
            Structured results from tool execution
        """
        pass


class ToolRegistry:
    """Central registry for tool discovery and management.
    
    Supports two tool registration models:
    1. Config-based: Tools defined in settings.tools (simple cases)
    2. Plugin-based: Tools implementing BaseTool interface (complex cases)
    
    Both can coexist. Plugins override config if registered.
    """

    def __init__(self):
        """Initialize registry with settings."""
        self.settings = Settings()
        self._plugin_tools: dict[str, Type[BaseTool]] = {}
        self._plugin_instances: dict[str, BaseTool] = {}

    # =========================================================================
    # Config-Based Tools (from settings.tools)
    # =========================================================================

    def get_tool_config(self, tool_name: str) -> dict[str, Any] | None:
        """Get configuration for a tool from settings.
        
        Supported config tools:
        - nmap: System scanning
        - nikto: Web scanning
        - sonarqube: Code analysis
        
        Args:
            tool_name: Name of tool to retrieve
            
        Returns:
            Dict with tool config, or None if not found
        """
        tool_name = tool_name.lower()
        tools = self.settings.tools

        if tool_name == "nmap":
            if not tools.nmap_enabled:
                return None
            return {
                "name": "nmap",
                "type": "scanner",
                "enabled": True,
                "path": tools.nmap_path,
            }

        if tool_name == "nikto":
            if not tools.nikto_enabled:
                return None
            return {
                "name": "nikto",
                "type": "scanner",
                "enabled": True,
                "path": tools.nikto_path,
            }

        if tool_name == "sonarqube":
            if not tools.sonarqube_enabled:
                return None
            return {
                "name": "sonarqube",
                "type": "analyzer",
                "enabled": True,
                "endpoint": tools.sonarqube_endpoint,
                "token": tools.sonarqube_token,
            }

        return None

    def is_tool_enabled(self, tool_name: str) -> bool:
        """Check if a tool is enabled in configuration.
        
        Args:
            tool_name: Name of tool to check
            
        Returns:
            True if tool exists and is enabled
        """
        config = self.get_tool_config(tool_name)
        return config is not None and config.get("enabled", False)

    def get_enabled_tools(self) -> list[str]:
        """Get list of all enabled tools.
        
        Returns:
            List of tool names that are enabled
        """
        enabled = []
        for tool_name in ["nmap", "nikto", "sonarqube"]:
            if self.is_tool_enabled(tool_name):
                enabled.append(tool_name)
        return enabled

    # =========================================================================
    # Plugin-Based Tools
    # =========================================================================

    def register_plugin_tool(self, tool_class: Type[BaseTool]) -> None:
        """Register a plugin-based tool.
        
        Args:
            tool_class: Class implementing BaseTool interface
        """
        instance = tool_class()
        self._plugin_tools[instance.tool_name] = tool_class
        self._plugin_instances[instance.tool_name] = instance

    def get_plugin_tool(self, tool_name: str) -> BaseTool | None:
        """Get instance of a registered plugin tool.
        
        Args:
            tool_name: Name of plugin tool
            
        Returns:
            Tool instance, or None if not registered
        """
        return self._plugin_instances.get(tool_name.lower())

    def is_plugin_tool(self, tool_name: str) -> bool:
        """Check if a tool is registered as a plugin.
        
        Args:
            tool_name: Name of tool to check
            
        Returns:
            True if plugin registered with this name
        """
        return tool_name.lower() in self._plugin_instances

    def get_all_plugin_tools(self) -> dict[str, BaseTool]:
        """Get all registered plugin tools.
        
        Returns:
            Dict mapping tool names to instances
        """
        return dict(self._plugin_instances)

    # =========================================================================
    # Unified Tool Discovery
    # =========================================================================

    def get_tool(self, tool_name: str) -> Any | None:
        """Get tool by name (checks plugins first, then config).
        
        Args:
            tool_name: Name of tool to retrieve
            
        Returns:
            Plugin instance if registered, config dict if exists, else None
        """
        # Check plugins first (they override config)
        if self.is_plugin_tool(tool_name):
            return self.get_plugin_tool(tool_name)

        # Fall back to config
        return self.get_tool_config(tool_name)

    def get_available_tools(self) -> dict[str, Any]:
        """Get all available tools (plugins + enabled config tools).
        
        Returns:
            Dict mapping tool names to tool objects/configs
        """
        available = {}

        # Add all plugins
        available.update(self._plugin_instances)

        # Add all enabled config tools
        for tool_name in self.get_enabled_tools():
            if tool_name not in available:
                config = self.get_tool_config(tool_name)
                if config:
                    available[tool_name] = config

        return available


# Global singleton instance for easy access
_tool_registry_instance: ToolRegistry | None = None


def get_tool_registry() -> ToolRegistry:
    """Get or create the global tool registry singleton.
    
    Returns:
        Global ToolRegistry instance
    """
    global _tool_registry_instance
    if _tool_registry_instance is None:
        _tool_registry_instance = ToolRegistry()
    return _tool_registry_instance
