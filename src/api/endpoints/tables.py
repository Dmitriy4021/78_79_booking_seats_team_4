from fastapi import APIRouter, status

from dependencies.services import TableServiceDep
from dependencies.user import CurrentStaffUser, CurrentUser
from schemas.table import TableCreate, TableInfo, TableUpdate

router = APIRouter()


@router.get(
    '/',
    response_model=list[TableInfo],
    summary='Get cafe tables',
    description='Get all tables of a cafe.',
)
async def get_tables(
    cafe_id: int,
    service: TableServiceDep,
    current_user: CurrentUser,
    show_active: bool | None = None,
) -> list[TableInfo]:
    """Get all tables of a cafe."""
    return await service.get_tables_by_cafe(
        cafe_id=cafe_id,
        current_user=current_user,
        show_active=show_active,
    )


@router.post(
    '/',
    response_model=TableInfo,
    status_code=status.HTTP_201_CREATED,
    summary='Create a cafe table',
    description='Create a new table in a cafe.',
)
async def create_table(
    cafe_id: int,
    table_in: TableCreate,
    service: TableServiceDep,
    current_user: CurrentStaffUser,
) -> TableInfo:
    """Create a table in a cafe."""
    return await service.create_table(
        cafe_id=cafe_id,
        table_in=table_in,
        current_user=current_user,
    )


@router.get(
    '/{table_id}',
    response_model=TableInfo,
    summary='Get a cafe table',
    description='Get a table by ID within a cafe.',
)
async def get_table(
    cafe_id: int,
    table_id: int,
    service: TableServiceDep,
    current_user: CurrentUser,
) -> TableInfo:
    """Get a table by ID within a cafe."""
    return await service.get_table_by_id(
        cafe_id=cafe_id,
        table_id=table_id,
        current_user=current_user,
    )


@router.patch(
    '/{table_id}',
    response_model=TableInfo,
    summary='Update a cafe table',
    description='Update a table within a cafe.',
)
async def update_table(
    cafe_id: int,
    table_id: int,
    table_in: TableUpdate,
    service: TableServiceDep,
    current_user: CurrentStaffUser,
) -> TableInfo:
    """Update a table within a cafe."""
    return await service.update_table(
        cafe_id=cafe_id,
        table_id=table_id,
        table_in=table_in,
        current_user=current_user,
    )
