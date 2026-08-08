from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()


@router.get("/api/health")
def healthcheck() -> JSONResponse:
    return JSONResponse({"status": "ok"})
