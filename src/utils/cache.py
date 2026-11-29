import inspect
import json
from collections.abc import Callable, Coroutine
from functools import wraps
from typing import Any

from fastapi.encoders import jsonable_encoder
from loguru import logger
from pydantic import TypeAdapter
from redis.exceptions import RedisError

from core.constants import REDIS_CACHE_TTL

AsyncFunc = Callable[..., Coroutine[Any, Any, Any]]


def cache_decorator(
    ttl: int = REDIS_CACHE_TTL,
    response_model: Any = None,
) -> Callable[[AsyncFunc], AsyncFunc]:
    """Cache endpoint function results."""

    def decorator(func: AsyncFunc) -> AsyncFunc:
        signature = inspect.signature(func)
        adapter = TypeAdapter(response_model) if response_model else None

        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            bound = signature.bind(*args, **kwargs)
            bound.apply_defaults()
            arguments = bound.arguments
            redis_client = arguments.get('redis')
            current_user = arguments.get('current_user')

            if redis_client is None or current_user is None:
                return await func(*args, **kwargs)

            cache_params = {
                'current_user_id': current_user.id,
                'current_user_role': current_user.role,
                'show_active': arguments.get('show_active'),
                'cafe_id': arguments.get('cafe_id'),
            }
            cache_params_json = json.dumps(cache_params, sort_keys=True)
            cache_key = f'{func.__name__}: {cache_params_json}'
            try:
                cache = await redis_client.get(cache_key)
            except RedisError:
                logger.warning(
                    'ОШИБКА REDIS: не удалось получить кеш для {}',
                    func.__name__,
                )
                return await func(*args, **kwargs)
            if cache is not None:
                logger.info('ДАННЫЕ ПОЛУЧЕНЫ ИЗ КЕШ: {}', func.__name__)
                return json.loads(cache)
            logger.info('ДАННЫХ НЕТ В КЭШ: {}. Получаем данные из БД', func.__name__)
            result = await func(*args, **kwargs)
            if adapter:
                result = adapter.validate_python(result, from_attributes=True)
            value = json.dumps(jsonable_encoder(result))
            try:
                await redis_client.set(cache_key, value, ex=ttl)
                logger.info(
                    'КЕШ СОХРАНЁН: {} (время жизни: {} сек.)',
                    func.__name__,
                    ttl,
                )
            except RedisError:
                logger.warning(
                    'ОШИБКА REDIS: не удалось сохранить кеш для {}',
                    func.__name__,
                )
                return result
            return result

        return wrapper

    return decorator


async def clear_cafe_cache(redis_client: Any) -> None:
    """Invalidate all cached cafe data."""
    patterns = ['get_all_cafes:*', 'get_cafe_by_id:*']

    try:
        for pattern in patterns:
            keys = [key async for key in redis_client.scan_iter(match=pattern)]
            if keys:
                await redis_client.delete(*keys)
                logger.info('КЭШ УДАЛЕН {}, УДАЛЕНО ЗАПИСЕЙ {}.', pattern, len(keys))
    except RedisError:
        logger.warning('ОШИБКА REDIS: не удалось очистить кэш')
