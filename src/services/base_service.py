"""Abstract base service for unified operation orchestration.

Defines the interface for all operation services (Scanner, Mitigator).
Ensures consistent pattern across the system.
"""

from abc import ABC, abstractmethod
from typing import Any


class BaseOperationService(ABC):
    """Abstract base for all operation services.
    
    Defines unified interface for Scanner and Mitigator services.
    All operation services must inherit from this and implement:
    - Operation type validation
    - Dynamic handler lookup via factory
    - Structured result formatting
    
    Example:
        class ScanService(BaseOperationService):
            ...
        
        class MitigationService(BaseOperationService):
            ...
    """

    @classmethod
    @abstractmethod
    def is_valid_operation_type(cls, operation_type: str) -> bool:
        """Check if operation type is supported.
        
        Args:
            operation_type: Type to validate (e.g., "system", "web", "code")
            
        Returns:
            True if supported, False otherwise
        """
        pass

    @classmethod
    @abstractmethod
    def get_supported_types(cls) -> tuple[str, ...]:
        """Return tuple of all supported operation types.
        
        Returns:
            Tuple of supported type strings
        """
        pass

    @classmethod
    @abstractmethod
    def execute(
        cls,
        operation_type: str,
        target: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Execute an operation and return results.
        
        Args:
            operation_type: Type of operation (validated by is_valid_operation_type)
            target: Target to operate on (URL, IP, file path, etc.)
            **kwargs: Additional operation-specific options
            
        Returns:
            Structured result dictionary
            
        Raises:
            ValueError: If operation_type is not supported
            Exception: If operation fails (from handler)
        """
        pass
