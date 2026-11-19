from fastapi import APIRouter, status

from dependencies.services import CafeServiceDep
from dependencies.user import CurrentStaffUser, CurrentUser
from models.cafe import Cafe
from schemas.cafe import CafeCreate, CafeInfo, CafeUpdate

router = APIRouter()


@router.get(
    '/',
    response_model=list[CafeInfo],
    summary='Get all cafes',
    description='Get a list of cafes.',
)
async def get_all_cafes(
    service: CafeServiceDep,
    current_user: CurrentUser,
    show_active: bool | None = None,
) -> list[Cafe]:
    """Get a list of cafes."""
    return await service.get_all_cafes(
        current_user=current_user,
        show_active=show_active,
    )


@router.post(
    '/',
    response_model=CafeInfo,
    status_code=status.HTTP_201_CREATED,
    response_model_exclude_none=True,
    summary='Create a cafe',
    description='Create a new cafe.',
)
async def create_new_cafe(
    cafe_in: CafeCreate,
    service: CafeServiceDep,
    current_user: CurrentStaffUser,
) -> Cafe:
    """Create a cafe."""
    return await service.create_cafe(cafe_in)


@router.get(
    '/{cafe_id}',
    response_model=CafeInfo,
    summary='Get a cafe',
    description='Get a cafe by its ID.',
)
async def get_cafe_by_id(
    cafe_id: int,
    service: CafeServiceDep,
    current_user: CurrentUser,
) -> Cafe:
    """Get a cafe by ID."""
    return await service.get_cafe_by_id(
        cafe_id=cafe_id,
        current_user=current_user,
    )


@router.patch(
    '/{cafe_id}',
    response_model=CafeInfo,
    summary='Update a cafe',
    description='Update an existing cafe.',
)
async def update_cafe(
    cafe_id: int,
    cafe_in: CafeUpdate,
    service: CafeServiceDep,
    current_user: CurrentStaffUser,
) -> Cafe:
    """Update a cafe."""
    return await service.update_cafe(
        cafe_id=cafe_id,
        cafe_in=cafe_in,
        current_user=current_user,
    )
