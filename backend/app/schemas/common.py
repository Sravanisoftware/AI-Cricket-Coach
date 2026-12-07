from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str


class ReadinessResponse(BaseModel):
    status: str
    database: str
    vector_store: str
    gemini_configured: bool


class MessageResponse(BaseModel):
    message: str
