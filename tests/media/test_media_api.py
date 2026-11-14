"""Endpoint tests: real FastAPI app, real service and image conversion, fake storage and fake auth."""

import uuid

import httpx
import pytest
from fastapi import FastAPI, status

from core.settings import settings
from dependencies.services import get_media_service
from models.user import User
from services.media import MediaService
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


async def test_upload_then_download(
    client: httpx.AsyncClient, login_as: LoginAs, admin: User
) -> None:
    login_as(admin)

    created = await upload(client, content=PNG)

    assert created.status_code == status.HTTP_201_CREATED
    media_id = uuid.UUID(created.json()['media_id'])
    assert uuid.UUID(str(media_id)).version == 4

    login_as(None)  # Downloading needs no authentication.
    fetched = await client.get(f'{MEDIA_URL}/{media_id}')

    assert fetched.status_code == status.HTTP_200_OK
    assert fetched.headers['content-type'] == 'image/jpeg'
    assert 'max-age' in fetched.headers['cache-control']
    assert fetched.content.startswith(JPEG_MAGIC)
    assert describe(fetched.content) == ('JPEG', 'RGB', (30, 20))


async def test_manager_can_upload(client: httpx.AsyncClient, login_as: LoginAs, manager: User) -> None:
    login_as(manager)

    response = await upload(client, content=make_image_bytes('JPEG'), name='p.jpg', mime='image/jpeg')

    assert response.status_code == status.HTTP_201_CREATED


async def test_regular_user_gets_403(
    client: httpx.AsyncClient, login_as: LoginAs, regular_user: User
) -> None:
    login_as(regular_user)

    response = await upload(client, content=PNG)

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert response.json()['code'] == status.HTTP_403_FORBIDDEN
    assert response.json()['message']


async def test_non_image_gets_400(client: httpx.AsyncClient, login_as: LoginAs, admin: User) -> None:
    login_as(admin)

    # The client claims it's a PNG but the content is gibberish.
    response = await upload(client, content=b'not an image', name='fake.png', mime='image/png')

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()['code'] == status.HTTP_400_BAD_REQUEST


async def test_gif_gets_400(client: httpx.AsyncClient, login_as: LoginAs, admin: User) -> None:
    login_as(admin)

    response = await upload(
        client, content=make_image_bytes('GIF', size=(8, 8)), name='a.gif', mime='image/gif'
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST


async def test_empty_file_gets_400(client: httpx.AsyncClient, login_as: LoginAs, admin: User) -> None:
    login_as(admin)

    response = await upload(client, content=b'')

    assert response.status_code == status.HTTP_400_BAD_REQUEST


async def test_oversized_file_gets_400(
    monkeypatch: pytest.MonkeyPatch, client: httpx.AsyncClient, login_as: LoginAs, admin: User
) -> None:
    monkeypatch.setattr(settings, 'media_max_bytes', 1000)
    login_as(admin)

    response = await upload(client, content=b'x' * 2000)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert 'too large' in response.json()['message']
    assert '1000 bytes' in response.json()['message']
    assert response.json()['code'] == status.HTTP_400_BAD_REQUEST


async def test_missing_file_field_gets_422_custom_error(
    client: httpx.AsyncClient, login_as: LoginAs, admin: User
) -> None:
    login_as(admin)

    response = await client.post(MEDIA_URL, data={'something': 'else'})

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    body = response.json()
    assert set(body) == {'code', 'message'}
    assert body['code'] == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert 'file' in body['message']


@pytest.mark.skip(
    reason='Authentication is not implemented yet (get_current_user)'
)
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
