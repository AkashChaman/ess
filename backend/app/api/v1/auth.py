from fastapi import APIRouter, status

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def auth_placeholder() -> dict[str, str]:
    return {"detail": "Not implemented yet — see Task 1.3"}
