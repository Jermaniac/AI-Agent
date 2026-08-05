from fastapi import APIRouter

from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
service = DashboardService()


@router.get("/metrics")
def get_metrics():
    return service.get_dashboard_metrics()


@router.post("/seed")
def seed_demo_data():
    return service.seed_demo_data()


@router.get("/conversations")
def get_conversations():
    return service.list_conversations()
