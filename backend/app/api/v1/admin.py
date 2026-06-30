from fastapi import APIRouter, status

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def admin_placeholder() -> dict[str, str]:
    return {"detail": "Not implemented yet — see Tasks 2.1, 2.2, 3.1, 4.1, 4.2"}
