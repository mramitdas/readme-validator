from fastapi import APIRouter

from src.routers.config import router as config_router
from src.routers.crawler import router as crawler_router
from src.routers.downloader import router as downloader_router
from src.routers.video import router as video_router

router = APIRouter(prefix="/api/v1")


router.include_router(config_router, prefix="")
router.include_router(crawler_router, prefix="")
router.include_router(downloader_router, prefix="")
router.include_router(video_router, prefix="")
