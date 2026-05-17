"""Domain exceptions - zero external dependencies"""


class DomainError(Exception):
    """Base domain exception"""
    pass


class EntityNotFoundError(DomainError):
    """Requested entity does not exist"""
    pass


class ValidationError(DomainError):
    """Input validation failed"""
    pass


class AgentError(DomainError):
    """Agent execution failed"""
    pass


class OrchestrationError(DomainError):
    """Workflow orchestration failed"""
    pass


class MemoryError(DomainError):
    """Memory operation failed"""
    pass
