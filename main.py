from dotenv import load_dotenv
from fastapi import FastAPI

from app.api.dashboard import router as dashboard_router
from app.api.whatsapp import router as whatsapp_router

load_dotenv()


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Assistant",
        version="1.0.0",
    )

    app.include_router(whatsapp_router)
    app.include_router(dashboard_router)

    return app


app = create_app()