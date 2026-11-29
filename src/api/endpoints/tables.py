from fastapi import APIRouter, status

from api.responses import AUTHENTICATED_ROUTER_RESPONSES, error_responses
from dependencies.services import TableServiceDep
from dependencies.user import CurrentStaffUser, CurrentUser
from models.table import Table
from schemas.table import TableCreate, TableInfo, TableUpdate

router = APIRouter(responses=AUTHENTICATED_ROUTER_RESPONSES)


@router.get(
    '/',
    response_model=list[TableInfo],
    summary='List tables',
    description=(
        '- `USER` sees active tables in active cafes regardless of `show_active`.\n'
        '- `MANAGER` sees active tables by default. Inactive cafes and `show_active=false` require '
        'an assignment to the cafe.\n'
        '- `ADMIN` sees all tables by default and can filter by `show_active`.'
    ),
    responses=error_responses({
        status.HTTP_403_FORBIDDEN: 'An inactive cafe or table list requires a manager assignment.',
        status.HTTP_404_NOT_FOUND: 'Cafe not found or inactive for `USER`.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid cafe ID or `show_active` query parameter.',
    }),
)
async def get_tables(
    cafe_id: int,
    service: TableServiceDep,
    current_user: CurrentUser,
    show_active: bool | None = None,
) -> list[Table]:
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
    summary='Create a table',
    description='`ADMIN` and assigned `MANAGER` can create tables in active or inactive cafes.',
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Bad request.',
        status.HTTP_403_FORBIDDEN: 'Table creation forbidden.',
        status.HTTP_404_NOT_FOUND: 'Cafe not found.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid cafe ID or table data.',
    }),
)
async def create_table(
    cafe_id: int,
    table_in: TableCreate,
    service: TableServiceDep,
    current_user: CurrentStaffUser,
) -> Table:
    """Create a table in a cafe."""
    return await service.create_table(
        cafe_id=cafe_id,
        table_in=table_in,
        current_user=current_user,
    )


@router.get(
    '/{table_id}',
    response_model=TableInfo,
    summary='Get a table by ID',
    description=(
        'The table must belong to the specified cafe. If either the cafe or table is inactive, '
        'only `ADMIN` and assigned `MANAGER` can read it.'
    ),
    responses=error_responses({
        status.HTTP_404_NOT_FOUND: 'The table is missing or inaccessible in this cafe.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid cafe ID or table ID.',
    }),
)
async def get_table(
    cafe_id: int,
    table_id: int,
    service: TableServiceDep,
    current_user: CurrentUser,
) -> Table:
    """Get a table by ID within a cafe."""
    return await service.get_table_by_id(
        cafe_id=cafe_id,
        table_id=table_id,
        current_user=current_user,
    )


@router.patch(
    '/{table_id}',
    response_model=TableInfo,
    summary='Update a table',
    description=(
        '`ADMIN` and assigned `MANAGER` can edit tables in active or inactive cafes and change `is_active`.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Bad request.',
        status.HTTP_403_FORBIDDEN: 'Table update forbidden.',
        status.HTTP_404_NOT_FOUND: 'Table not found in the requested cafe.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid cafe ID, table ID, or update data.',
    }),
)
async def update_table(
    cafe_id: int,
    table_id: int,
    table_in: TableUpdate,
    service: TableServiceDep,
    current_user: CurrentStaffUser,
) -> Table:
    """Update a table within a cafe."""
    return await service.update_table(
        cafe_id=cafe_id,
        table_id=table_id,
        table_in=table_in,
        current_user=current_user,
    )
