from fastapi import APIRouter, status

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("/", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def documents_placeholder() -> dict[str, str]:
    return {"detail": "Not implemented yet — see Task 3.2"}
