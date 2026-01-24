"""DroidGuard AI v2.0 - FastAPI Application Entry Point."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import settings
from .core.database import init_db, close_db
from .core.events import EventEmitter
from .api import auth, devices, apks, scans, decisions, websocket
from . import services
from .orchestrator import MissionControl


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager.

    Handles startup and shutdown events.
    """
    # Startup
    await init_db()

    # Initialize event emitter
    event_emitter = EventEmitter()
    app.state.event_emitter = event_emitter

    # Initialize decision service
    decision_service = services.decision.DecisionService(event_emitter)
    services.decision.decision_service = decision_service

    # Initialize MissionControl (orchestrator)
    mission_control = MissionControl(
        event_emitter=event_emitter,
        decision_service=decision_service,
    )
    await mission_control.initialize()
    app.state.mission_control = mission_control

    # Initialize WebSocket events
    from .api.websocket import initialize_websocket_events
    initialize_websocket_events(event_emitter)

    # Initialize MCP tools
    from .mcp.registry import initialize_mcp_tools
    await initialize_mcp_tools()

    # Initialize RAG (if enabled)
    if settings.RAG_ENABLED:
        from .rag.query import rag_query_engine
        await rag_query_engine.initialize()

    yield

    # Shutdown
    if hasattr(app.state, 'mission_control'):
        await app.state.mission_control.shutdown()
    from .mcp.registry import cleanup_mcp_tools
    await cleanup_mcp_tools()
    await close_db()


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version="2.0.0",
    description="Agentic Android Security Testing Platform",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(devices.router, prefix="/api/v1/devices", tags=["Devices"])
app.include_router(apks.router, prefix="/api/v1/apks", tags=["APKs"])
app.include_router(scans.router, prefix="/api/v1/scans", tags=["Scans"])
app.include_router(decisions.router, prefix="/api/v1", tags=["Decisions"])
app.include_router(websocket.router, tags=["WebSocket"])


@app.get("/health")
async def health_check():
    """Health check endpoint.

    Returns:
        Health status with version info.
    """
    # Check MCP tools health
    from .mcp.registry import health_check_tools
    tools_health = await health_check_tools()

    return {
        "status": "healthy",
        "version": "2.0.0",
        "environment": settings.APP_ENV,
        "tools": tools_health,
        "rag_enabled": settings.RAG_ENABLED
    }


@app.get("/")
async def root():
    """Root endpoint.

    Returns:
        Welcome message with API info.
    """
    return {
        "message": "DroidGuard AI v2.0 API",
        "docs": "/docs",
        "health": "/health"
    }
