from fastapi import APIRouter, status

router = APIRouter(prefix="/payslips", tags=["payslips"])


@router.get("/", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def payslips_placeholder() -> dict[str, str]:
    return {"detail": "Not implemented yet — see Task 3.1"}
