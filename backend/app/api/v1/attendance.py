from fastapi import APIRouter, status

router = APIRouter(prefix="/attendance", tags=["attendance"])


@router.get("/", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def attendance_placeholder() -> dict[str, str]:
    return {"detail": "Not implemented yet — see Task 2.3"}
