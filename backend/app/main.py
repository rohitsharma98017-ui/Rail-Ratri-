"""RailRoute FastAPI Application Entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import router
from backend.app.core.timetable import timetable_store


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup and shutdown lifecycle."""
    print("=" * 70)
    print("Initializing RailRoute In-Memory Timetable Store...")
    timetable_store.load()
    print(f"Loaded {len(timetable_store.stations):,} stations.")
    print(f"Loaded {len(timetable_store.trains):,} trains.")
    print(f"Loaded {sum(len(s) for s in timetable_store.schedules.values()):,} schedule stops.")
    print("RailRoute Routing Engine Ready.")
    print("=" * 70)
    yield


app = FastAPI(
    title="RailRoute API",
    description="Time-aware Indian Railways journey planner with dual routing engines (RAPTOR & Dijkstra).",
    version="1.0.0",
    lifespan=lifespan,
)

# Enable CORS for local Vite development & Docker deployments
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
