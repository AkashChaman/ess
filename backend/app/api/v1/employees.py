from fastapi import APIRouter, status

router = APIRouter(prefix="/employees", tags=["employees"])


@router.get("/", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def employees_placeholder() -> dict[str, str]:
    return {"detail": "Not implemented yet — see Task 2.1"}
