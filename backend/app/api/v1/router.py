from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    chat,
    health,
    knowledge,
    performance,
    profiles,
    quizzes,
    training_plans,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(profiles.router)
api_router.include_router(performance.router)
api_router.include_router(training_plans.router)
api_router.include_router(chat.router)
api_router.include_router(knowledge.router)
api_router.include_router(quizzes.router)
