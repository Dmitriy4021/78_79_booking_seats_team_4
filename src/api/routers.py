from fastapi import APIRouter

from api.endpoints.actions import router as actions_router
from api.endpoints.auth import router as auth_router
from api.endpoints.booking import router as booking_router
from api.endpoints.cafes import router as cafes_router
from api.endpoints.dishes import router as dishes_router
from api.endpoints.media import router as media_router
from api.endpoints.tables import router as tables_router
from api.endpoints.time_slots import router as time_slots_router
from api.endpoints.users import router as users_router

from core.settings import settings

v1_api_router = APIRouter(prefix=settings.api_v1_prefix)


v1_api_router.include_router(actions_router, prefix='/actions', tags=['Actions', 'Promotions'])
v1_api_router.include_router(auth_router, prefix='/auth', tags=['Authentication'])
v1_api_router.include_router(booking_router, prefix='/booking', tags=['Booking'])
v1_api_router.include_router(cafes_router, prefix='/cafes', tags=['Cafes'])
v1_api_router.include_router(tables_router, prefix='/cafes/{cafe_id}/tables', tags=['Tables'])
v1_api_router.include_router(time_slots_router, prefix='/cafes/{cafe_id}/time_slots', tags=['Time slots'])
v1_api_router.include_router(dishes_router, prefix='/dishes', tags=['Dishes'])
v1_api_router.include_router(media_router, prefix='/media', tags=['Media'])
v1_api_router.include_router(users_router, prefix='/users', tags=['Users'])
