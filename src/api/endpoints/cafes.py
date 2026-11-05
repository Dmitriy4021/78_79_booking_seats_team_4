from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from api.dependencies.db import get_session
from crud.cafe import cafe_crud
from schemas.cafe import CafeCreate, CafeInfo, CafeUpdate


router = APIRouter()

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get('/', response_model=list[CafeInfo])
async def get_all_cafes(
    session: SessionDep,
    show_active: bool = True,
):
    return await cafe_crud.get_multi(
        session,
        show_active=show_active,
    )


@router.post(
    '/',
    response_model=CafeInfo,
    response_model_exclude_none=True,
    status_code=status.HTTP_201_CREATED,
)
async def create_new_cafe(
    cafe: CafeCreate,
    session: SessionDep,
):
    new_cafe = await cafe_crud.create(cafe, session)
    return new_cafe


@router.get('/{cafe_id}', response_model=CafeInfo)
async def get_cafe(
    cafe_id: int,
    session: SessionDep,
):
    cafe = await cafe_crud.get(cafe_id, session)

    if cafe is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Cafe not found',
        )

    return cafe


@router.patch(
    '/{cafe_id}',
    response_model=CafeInfo,
    response_model_exclude_none=True,
)
async def partially_update_cafe(
    cafe_id: int,
    obj_in: CafeUpdate,
    session: SessionDep,
):
    cafe = await cafe_crud.get(cafe_id, session)

    if cafe is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Cafe not found',
        )

    cafe = await cafe_crud.update(cafe, obj_in, session)
    return cafe
