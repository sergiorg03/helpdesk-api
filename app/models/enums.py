from enum import StrEnum


class UserRole(StrEnum):
    """User roles defining access permissions in the system.

    - ADMIN: Full access to all resources, user management, role assignment.
    - TECHNICIAN: Can view and update assigned tickets, add comments.
    - CUSTOMER: Can create tickets, view own tickets, add comments to own tickets.
    """
    ADMIN = "ADMIN"
    TECHNICIAN = "TECHNICIAN"
    CUSTOMER = "CUSTOMER"


class TicketStatus(StrEnum):
    """Ticket lifecycle statuses.

    - OPEN: Newly created, awaiting assignment or triage.
    - IN_PROGRESS: Technician actively working on the ticket.
    - PENDING: Waiting for customer response or external dependency.
    - CLOSED: Resolved and closed.
    """
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    PENDING = "PENDING"
    CLOSED = "CLOSED"


class TicketPriority(StrEnum):
    """Ticket priority levels for triage and SLA management.

    - LOW: Minor issues, no urgent timeline.
    - MEDIUM: Standard issues, normal response time.
    - HIGH: Important issues requiring prompt attention.
    - CRITICAL: Severe issues requiring immediate response.
    """
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"