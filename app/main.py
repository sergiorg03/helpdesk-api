from fastapi import FastAPI

from app.api.routes.auth import router as auth_router
from app.api.routes.comments import router as comments_router
from app.api.routes.ticket_history import router as ticket_history_router
from app.api.routes.tickets import router as tickets_router
from app.api.routes.users import router as user_router

app = FastAPI(
    title="HelpDesk API",
    description="REST API for managing technical support tickets.",
    version="0.1.0",
    # OpenAPI tags metadata for organized docs
    openapi_tags=[
        {"name": "Health", "description": "Service health checks"},
        {"name": "Authentication", "description": "Login and token management"},
        {"name": "Users", "description": "User management (admin)"},
        {"name": "Tickets", "description": "Ticket CRUD and assignment"},
        {"name": "Comments", "description": "Ticket discussion threads"},
        {"name": "Ticket History", "description": "Audit trail for ticket changes"},
    ],
)

app.include_router(auth_router)
app.include_router(tickets_router)
app.include_router(comments_router)
app.include_router(ticket_history_router)
app.include_router(user_router)


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for load balancers and monitoring.

    Returns:
        Simple status response indicating service is running.
    """
    return {"status": "healthy"}
