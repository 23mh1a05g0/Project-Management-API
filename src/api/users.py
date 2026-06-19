from fastapi import APIRouter

from src.dependencies import CurrentUser
from src.schemas.user import UserResponse

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current authenticated user",
)
def get_me(current_user: CurrentUser):
    """
    Returns the profile of the currently authenticated user.

    Requires a valid **Bearer** JWT token in the `Authorization` header.
    """
    return current_user
