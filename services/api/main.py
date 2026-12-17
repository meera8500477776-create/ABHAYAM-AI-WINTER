"""New FastAPI contract for ABHAYAM's target architecture.

Architecture scaffold only: it does NOT imply the AWS services or real-time
sound detection are connected. Legacy prototype remains unchanged.
"""
from __future__ import annotations
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(
    title="ABHAYAM AI",
    version="0.1.0",
    description="Accessible, explicit-consent APIs; AWS adapters are not configured.",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

class Capability(BaseModel):
    id: str
    label: str
    state: str = Field(pattern="^(prototype|planned|unverified)$")

class Status(BaseModel):
    application: str
    phase: str
    ai_connected: bool
    cloud_connected: bool
    capabilities: list[Capability]

CAPABILITIES = [
    Capability(id="F01", label="Live captions", state="planned"),
    Capability(id="F02", label="Sound intelligence", state="prototype"),
    Capability(id="F03", label="Visual sound radar", state="planned"),
    Capability(id="F04", label="Agentic Bedrock brain", state="planned"),
    Capability(id="F05", label="Visual and haptic alerts", state="prototype"),
]

@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "mode": "architecture_scaffold"}

@app.get("/api/v1/status", response_model=Status)
def status() -> Status:
    return Status(
        application="ABHAYAM AI",
        phase="architecture_realign",
        ai_connected=False,
        cloud_connected=False,
        capabilities=CAPABILITIES,
    )
