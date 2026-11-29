"""Endpoint tests: real FastAPI app, real service and image conversion, fake storage and fake auth."""

import uuid
from collections.abc import AsyncIterator

import httpx
import pytest
from fastapi import FastAPI, status

from core.constants import MEDIA_MULTIPART_OVERHEAD
from core.settings import settings
from dependencies.services import get_media_service
from services.media.service import MediaService
from tests.media.helpers import JPEG_MAGIC, describe, make_image_bytes
from tests.typings import LoginAs

MEDIA_URL = f'{settings.api_v1_prefix}/media'
PNG = make_image_bytes('PNG', size=(30, 20), mode='RGBA')


@pytest.fixture(autouse=True)
def _use_fake_media_service(app: FastAPI, media_service: MediaService) -> None:
    app.dependency_overrides[get_media_service] = lambda: media_service


async def upload(
    client: httpx.AsyncClient,
    *,
    content: bytes,
    name: str = 'photo.png',
    mime: str = 'image/png',
) -> httpx.Response:
    return await client.post(MEDIA_URL, files={'file': (name, content, mime)})


# --- POST /media --------------------------------------------------------------------------------------------


@pytest.mark.usefixtures('as_admin')
async def test_upload_then_download(client: httpx.AsyncClient, login_as: LoginAs) -> None:
    created = await upload(client, content=PNG)

    assert created.status_code == status.HTTP_201_CREATED
    media_id = uuid.UUID(created.json()['media_id'])
    assert uuid.UUID(str(media_id)).version == 4

    login_as(None)  # Downloading needs no authentication.
    fetched = await client.get(f'{MEDIA_URL}/{media_id}')

    assert fetched.status_code == status.HTTP_200_OK
    assert fetched.headers['content-type'] == 'image/jpeg'
    assert 'immutable' in fetched.headers['cache-control']
    assert fetched.content.startswith(JPEG_MAGIC)
    assert describe(fetched.content) == ('JPEG', 'RGB', (30, 20))


@pytest.mark.usefixtures('as_manager')
async def test_manager_can_upload(client: httpx.AsyncClient) -> None:
    response = await upload(client, content=make_image_bytes('JPEG'), name='p.jpg', mime='image/jpeg')

    assert response.status_code == status.HTTP_201_CREATED


@pytest.mark.usefixtures('as_regular_user')
async def test_regular_user_gets_403(client: httpx.AsyncClient) -> None:
    response = await upload(client, content=PNG)

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert response.json()['code'] == status.HTTP_403_FORBIDDEN
    assert response.json()['message']


@pytest.mark.usefixtures('as_admin')
async def test_non_image_gets_400(client: httpx.AsyncClient) -> None:
    # The client claims it's a PNG but the content is gibberish.
    response = await upload(client, content=b'not an image', name='fake.png', mime='image/png')

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()['code'] == status.HTTP_400_BAD_REQUEST


@pytest.mark.usefixtures('as_admin')
async def test_gif_gets_400(client: httpx.AsyncClient) -> None:
    response = await upload(
        client, content=make_image_bytes('GIF', size=(8, 8)), name='a.gif', mime='image/gif'
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.usefixtures('as_admin')
async def test_empty_file_gets_400(client: httpx.AsyncClient) -> None:
    response = await upload(client, content=b'')

    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.usefixtures('as_admin')
async def test_oversized_file_gets_400(monkeypatch: pytest.MonkeyPatch, client: httpx.AsyncClient) -> None:
    monkeypatch.setattr(settings, 'media_max_bytes', 1000)
    response = await upload(client, content=b'x' * 2000)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'too large' in response.json()['message']
    assert '1000 bytes' in response.json()['message']
    assert response.json()['code'] == status.HTTP_400_BAD_REQUEST


@pytest.mark.usefixtures('as_admin')
async def test_body_over_limit_gets_400_before_reading(client: httpx.AsyncClient) -> None:
    response = await upload(client, content=b'x' * (settings.media_max_bytes + MEDIA_MULTIPART_OVERHEAD + 1))

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert set(response.json()) == {'code', 'message'}
    assert response.json()['code'] == status.HTTP_400_BAD_REQUEST
    assert 'too large' in response.json()['message']


@pytest.mark.usefixtures('as_admin')
async def test_chunked_body_over_limit_gets_400(client: httpx.AsyncClient) -> None:
    async def chunks() -> AsyncIterator[bytes]:
        # No Content-Length: the size is only known while reading.
        # Browsers always declare it, but a client can still send a chunked body.
        yield b'--b\r\nContent-Disposition: form-data; name="file"; filename="a.png"\r\n\r\n'
        for _ in range(7):
            yield b'x' * 1024 * 1024

    response = await client.post(
        MEDIA_URL, content=chunks(), headers={'Content-Type': 'multipart/form-data; boundary=b'}
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'too large' in response.json()['message']


@pytest.mark.usefixtures('as_admin')
async def test_missing_file_field_gets_422_custom_error(client: httpx.AsyncClient) -> None:
    response = await client.post(MEDIA_URL, data={'something': 'else'})

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    body = response.json()
    assert set(body) == {'code', 'message'}
    assert body['code'] == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert 'file' in body['message']


async def test_unauthenticated_upload_gets_401(client: httpx.AsyncClient) -> None:
    response = await upload(client, content=PNG)

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# --- GET /media/{id} ---------------------------------------------------------------------------


async def test_unknown_id_gets_404(client: httpx.AsyncClient) -> None:
    response = await client.get(f'{MEDIA_URL}/{uuid.uuid4()}')

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json()['code'] == status.HTTP_404_NOT_FOUND


async def test_malformed_id_gets_422(client: httpx.AsyncClient) -> None:
    response = await client.get(f'{MEDIA_URL}/not-a-uuid')

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert set(response.json()) == {'code', 'message'}
