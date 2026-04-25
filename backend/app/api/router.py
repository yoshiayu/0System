from app.api.auth import router as auth_router
from fastapi import APIRouter

from app.api.health import router as health_router
from app.api.proposal import router as proposal_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(proposal_router)
