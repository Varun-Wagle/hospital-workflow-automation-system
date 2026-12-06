from fastapi import APIRouter

from app.api.v1 import auth, intake, patients


api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(patients.router)
api_router.include_router(intake.router)
