from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.db import close_driver
from app.routes import dashboard, disruptions, health, network, routes, shipments


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    close_driver()


app = FastAPI(
    title="Logistics Network Risk Explorer API",
    description="Graph-powered supply chain risk analysis backed by CognoDB",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)},
    )


app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(dashboard.router, prefix="/api", tags=["dashboard"])
app.include_router(network.router, prefix="/api", tags=["network"])
app.include_router(shipments.router, prefix="/api", tags=["shipments"])
app.include_router(disruptions.router, prefix="/api", tags=["disruptions"])
app.include_router(routes.router, prefix="/api", tags=["routes"])
