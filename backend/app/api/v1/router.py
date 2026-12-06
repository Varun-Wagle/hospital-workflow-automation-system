from fastapi import APIRouter

from app.api.v1 import auth, billing, clinical, dashboard, intake, operations, patients, scheduling


api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(patients.router)
api_router.include_router(intake.router)
api_router.include_router(scheduling.router)
api_router.include_router(billing.router)
api_router.include_router(clinical.router)
api_router.include_router(operations.router)
api_router.include_router(dashboard.router)
