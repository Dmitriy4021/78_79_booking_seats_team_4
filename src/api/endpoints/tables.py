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
    summary='List visible tables in a cafe',
    description=(
        '- `USER` sees only active tables in an active cafe regardless of `show_active`.\n'
        '- `MANAGER` can view active and inactive tables in assigned cafes, whether the cafe is active '
        'or inactive. In other active cafes, only active tables are accessible. '
        'Tables in other inactive cafes are inaccessible. '
        'The list returns active tables by default or with `show_active=true`. '
        'Use `show_active=false` to list inactive tables in an assigned cafe.\n'
        '- `ADMIN` sees all tables in any cafe by default. Set `show_active=true` for active tables '
        'or `show_active=false` for inactive tables.'
    ),
    responses=error_responses({
        status.HTTP_403_FORBIDDEN: (
            'A manager requested an inactive cafe or inactive tables outside their assignments.'
        ),
        status.HTTP_404_NOT_FOUND: 'Cafe does not exist, or a USER requested an inactive cafe.',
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
    summary='Create a table in an active cafe',
    description=(
        'Create a table in the active cafe identified by `cafe_id`.\n\n'
        'Only `ADMIN` or a `MANAGER` assigned to the cafe can create the table.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Error parsing request body.',
        status.HTTP_403_FORBIDDEN: (
            'Only administrators or managers assigned to this cafe can create a table in it.'
        ),
        status.HTTP_404_NOT_FOUND: 'Cafe not found or inactive.',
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
    summary='Get a table by ID within a cafe',
    description=(
        'The table must belong to the cafe in the path.\n\n'
        '- `USER` can read only active tables in active cafes.\n'
        '- `MANAGER` can view active and inactive tables in assigned cafes, whether the cafe is active '
        'or inactive. In other active cafes, only active tables are accessible. '
        'Tables in other inactive cafes are inaccessible.\n'
        '- `ADMIN` can read active or inactive tables in any cafe.'
    ),
    responses=error_responses({
        status.HTTP_403_FORBIDDEN: (
            'A manager requested an inactive cafe or an inactive table outside their assignments.'
        ),
        status.HTTP_404_NOT_FOUND: (
            'Cafe or table not found, table belongs to another cafe, '
            'or a USER requested an inactive cafe or table.'
        ),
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
    summary='Partially update a table in a cafe',
    description=(
        'Only `ADMIN` or a `MANAGER` assigned to the cafe can update a table belonging to that cafe. '
        'The cafe and table may be active or inactive.\n\n'
        'Omitted fields keep their values. '
        'Set `is_active` to activate or deactivate the table.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Error parsing request body.',
        status.HTTP_403_FORBIDDEN: (
            'Only administrators or managers assigned to this cafe can update a table in it.'
        ),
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
