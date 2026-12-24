from fastapi import APIRouter, Depends

from app.core.dependencies import require_role
from app.models.user import User


router = APIRouter(
    prefix="/admin",
    tags=["Admin"]
)


@router.get("/dashboard")
async def admin_dashboard(
    current_user: User = Depends(require_role("admin"))
):

    return {
        "message": "Welcome to the Admin Dashboard",
        "user": current_user.full_name,
        "role": current_user.role
    }
