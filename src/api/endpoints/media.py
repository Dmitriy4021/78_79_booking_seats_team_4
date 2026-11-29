"""HTTP endpoints for images (``/media``)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, File, UploadFile, status
from fastapi.responses import FileResponse

from api.responses import error_responses
from core.settings import settings
from dependencies.services import MediaServiceDep
from dependencies.user import CurrentStaffUser
from schemas.media import MediaInfo

MEDIA_CACHE_CONTROL = 'public, max-age=31536000, immutable'

router = APIRouter()


@router.post(
    path='',
    response_model=MediaInfo,
    status_code=status.HTTP_201_CREATED,
    summary='Upload an image',
    description=(
        '`ADMIN` and `MANAGER` can upload JPEG or PNG. Images are stored as JPEG. '
        'The file size limit is 5 MB by default.'
    ),
    responses=error_responses({
        status.HTTP_400_BAD_REQUEST: 'Empty, oversized or invalid JPEG or PNG file.',
        status.HTTP_401_UNAUTHORIZED: 'Authentication required.',
        status.HTTP_403_FORBIDDEN: 'Image upload forbidden.',
        status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid request or image could not be saved.',
    }),
)
async def upload_media(
    file: Annotated[UploadFile, File(description='Image file: JPG or PNG, up to 5 MB')],
    current_user: CurrentStaffUser,
    service: MediaServiceDep,
) -> MediaInfo:
    """Upload an image (``POST /media``)."""
    data = await file.read(size=settings.media_max_bytes + 1)
    media = await service.upload(current_user, data)
    return MediaInfo(media_id=media.id)


@router.get(
    path='/{media_id}',
    response_class=FileResponse,
    summary='Get an image',
    description='Public access to the JPEG image.',
    responses={
        status.HTTP_200_OK: {
            'description': 'JPEG image.',
            'content': {'image/jpeg': {'schema': {'type': 'string', 'format': 'binary'}}},
        },
        **error_responses({
            status.HTTP_404_NOT_FOUND: 'Image not found.',
            status.HTTP_422_UNPROCESSABLE_CONTENT: 'Invalid media ID.',
        }),
    },
)
async def get_media(media_id: uuid.UUID, service: MediaServiceDep) -> FileResponse:
    """Return an image as JPEG binary data (``GET /media/{media_id}``)."""
    path = await service.get_image_path(media_id)
    return FileResponse(path, media_type='image/jpeg', headers={'Cache-Control': MEDIA_CACHE_CONTROL})
