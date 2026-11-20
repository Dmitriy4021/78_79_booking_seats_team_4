"""HTTP endpoints for images (``/media``)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, File, UploadFile, status
from fastapi.responses import FileResponse

from core.settings import settings
from dependencies.services import MediaServiceDep
from dependencies.user import CurrentStaffUser
from schemas.error import CustomError
from schemas.media import MediaInfo

MEDIA_CACHE_CONTROL = 'public, max-age=31536000, immutable'

router = APIRouter()


@router.post(
    path='',  # POST /media
    response_model=MediaInfo,
    status_code=status.HTTP_201_CREATED,
    summary='Upload an image',
    description=(
        'Upload an image (JPG or PNG, up to 5 MB).\n\n'
        'The image is converted to JPEG.\n\n'
        '**Permissions:** only administrators and managers.'
    ),
    responses={
        status.HTTP_400_BAD_REQUEST: {
            'model': CustomError,
            'description': (
                '400: Bad Request - The file is empty, too large, not an image, or not JPEG or PNG'
            ),
        },
        status.HTTP_401_UNAUTHORIZED: {
            'model': CustomError,
            'description': '401: Unauthorized',
        },
        status.HTTP_403_FORBIDDEN: {
            'model': CustomError,
            'description': '403: Forbidden - Only administrators and managers can upload images',
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            'model': CustomError,
            'description': '422: Unprocessable content - The image could not be saved',
        },
    },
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
    path='/{media_id}',  # GET /media/{media_id}
    response_class=FileResponse,
    summary='Get an image',
    description=('Return the image as JPEG binary data.\n\nDoes not require authentication.'),
    responses={
        status.HTTP_200_OK: {
            'description': 'The image in JPEG format',
            'content': {'image/jpeg': {'schema': {'type': 'string', 'format': 'binary'}}},
        },
        status.HTTP_404_NOT_FOUND: {
            'model': CustomError,
            'description': '404: Image not found',
        },
    },
)
async def get_media(media_id: uuid.UUID, service: MediaServiceDep) -> FileResponse:
    """Return an image as JPEG binary data (``GET /media/{media_id}``)."""
    path = await service.get_image_path(media_id)
    return FileResponse(path, media_type='image/jpeg', headers={'Cache-Control': MEDIA_CACHE_CONTROL})
