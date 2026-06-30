from fastapi import APIRouter, status

router = APIRouter(prefix="/leave", tags=["leave"])


@router.get("/", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def leave_placeholder() -> dict[str, str]:
    return {"detail": "Not implemented yet — see Task 2.2"}
