from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse

from ..config import STATIC_DIR
from ..session import is_authenticated

router = APIRouter()


@router.get("/")
def root(request: Request):
    if not is_authenticated(request):
        return RedirectResponse(url="/login", status_code=307)
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return JSONResponse({"message": "Frontend static build not found"}, status_code=503)


@router.get("/login")
@router.get("/login/")
def login_page():
    login_path = STATIC_DIR / "login.html"
    if login_path.exists():
        return FileResponse(login_path)
    return JSONResponse({"message": "Login page not available"}, status_code=503)
