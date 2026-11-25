from typing import Any

from loguru import logger
from pydantic import ConfigDict, ValidationError, field_validator
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from core.enums import UserRole
from core.security import create_access_token, get_password_hash, verify_password
from core.settings import settings
from crud.user import user_crud
from exceptions import UnprocessableError
from models.user import User
from schemas.base import BaseSchema
from schemas.user import AuthData, EmailField, PhoneNumber, TokenData, UserCreate, UserUpdate, Username
from services.booking.service import BookingService
from services.notifications.dispatcher import notify_canceled_bookings, notify_user_deactivated
from services.validators import (
    check_duplicate,
    check_forbidden_fields,
    check_user_rights,
    get_object_or_error,
    is_deactivation_transition,
)
from utils.common import utcnow

# Service constants
USER_SELF_FORBIDDEN_FIELDS = {'role', 'is_active'}
USER_UNIQUE_FIELDS = {'email', 'phone', 'tg_id'}
USER_RULES: dict[str, Any] = {
    UserRole.ADMIN: {'has_access': (UserRole.MANAGER, UserRole.USER), 'forbidden_fields': None},
    UserRole.MANAGER: {'has_access': (UserRole.USER,), 'forbidden_fields': ('role',)},
    UserRole.USER: {'has_access': None, 'forbidden_fields': ('role', 'is_active')},
    'service_attributes': {'checking_field': 'role'},
}

# Logger messages
INTERNAL_DATABASE_ERROR_MESSAGE = 'Internal Database Error'
USER_SUCCESSFUL_REGISTRATION_MESSAGE = '{username} has been successfully registered'
USER_SUCCESSFUL_UPDATE_MESSAGE = '{username} has been successfully updated'
USER_PERFORM_UPDATE_MESSAGE = '{username} starts update User with id={user_id}'
USER_PERFORM_GET_MESSAGE = '{username} gets User with id={user_id}'
USER_PERFORM_GET_LIST_MESSAGE = '{username} gets User list'
FIRST_ADMIN_NOT_SET_LOG_MESSAGE = (
    'FIRST_ADMIN_EMAIL / FIRST_ADMIN_PASSWORD are not set: the first administrator is not created'
)
FIRST_ADMIN_INVALID_LOG_MESSAGE = 'FIRST_ADMIN_* settings are not valid user data: {errors}'
FIRST_ADMIN_EXISTS_LOG_MESSAGE = (
    'First administrator is not created: user {email} already exists (role {role})'
)
FIRST_ADMIN_CREATED_LOG_MESSAGE = 'Created the first administrator {email}'


class FirstAdminCreate(UserCreate):
    """Registration data of the first administrator: a ``UserCreate`` with the ``ADMIN`` role."""

    role: UserRole = UserRole.ADMIN

    @classmethod
    @field_validator('username', mode='after')
    def validate_username(cls, username: str) -> str:
        """Redefine username validation to pass 'admin' and other reserved names."""
        return username


class UserDB(BaseSchema):
    """Change clean password field into hashed."""

    username: Username | None = None
    password_hash: str | None = None
    email: EmailField | None = None
    phone: PhoneNumber | None = None
    tg_id: str | None = None

    model_config = ConfigDict(extra='allow')


class UserService:
    """Respond to work with Users in Database.

    Perform standart methods with model, authenticate and other procedures that can be implemented.

    Parameters
    ----------
    session
        Session that works with database, serves to commit any changes in User state.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._crud = user_crud
        self._booking_service = BookingService(session)

    async def create(self, obj_in: UserCreate) -> User:
        """Create new User, hash password and exclude duplicated values with error.

        Parameters
        ----------
        obj_in
            Schema with required to register new User values.

        Returns
        -------
        new_user
            User Instance if it was successfully pushed in to database.

        Raises
        ------
        BadRequestError
            If duplicated value in unique field has been found in database.

        SQLAlchemyError
            If something gone wrong with writing in database table.
        """
        for field in USER_UNIQUE_FIELDS:
            await check_duplicate(self._session, User, field, getattr(obj_in, field))

        raw_password = obj_in.password
        password_hash = get_password_hash(raw_password)
        updated_obj = UserDB(**obj_in.model_dump(exclude={'password'}), password_hash=password_hash)

        try:
            new_user = await self._crud.create(obj_in=updated_obj, session=self._session)
            await self._session.commit()
            logger.info(USER_SUCCESSFUL_REGISTRATION_MESSAGE.format(username=new_user.username))
            return new_user
        except SQLAlchemyError:
            await self._session.rollback()
            logger.exception(INTERNAL_DATABASE_ERROR_MESSAGE)
            raise

    async def create_first_admin(self) -> User | None:
        """Create the administrator from the ``FIRST_ADMIN_*`` settings, unless that user already exists."""
        email = settings.first_admin_email
        password = settings.first_admin_password
        if not email or not password:
            logger.warning(FIRST_ADMIN_NOT_SET_LOG_MESSAGE)
            return None

        try:
            admin_in = FirstAdminCreate(
                username=settings.first_admin_username,
                email=email,
                password=password,
            )
        except ValidationError as exc:
            logger.error(FIRST_ADMIN_INVALID_LOG_MESSAGE, errors=exc)
            raise

        existing = await self._crud.get_by_email_or_phone(email, self._session)
        if existing is not None:
            logger.info(FIRST_ADMIN_EXISTS_LOG_MESSAGE, email=admin_in.email, role=existing.role)
            return None

        admin = await self.create(admin_in)
        logger.info(FIRST_ADMIN_CREATED_LOG_MESSAGE, email=admin.email)
        return admin

    async def update(self, obj_in: UserUpdate, current_user: User, db_obj: User | None = None) -> User:
        """Update User, also hash password if it in schema and write it into database.

        Parameters
        ----------
        db_obj
            User instance that should be updated. If it is missing, than it is current_user instance
        obj_in
            Schema with new User information.
        current_user
            User that perform update

        Returns
        -------
        user
            Updated User instance.

        Raises
        ------
        BadRequestError
            If duplicated value in unique field has been found in database.

        SQLAlchemyError
            If something gone wrong with writing in database table.
        """
        if db_obj is None:
            db_obj = current_user
            check_forbidden_fields(
                USER_SELF_FORBIDDEN_FIELDS,
                obj_in.model_dump(exclude_none=True, exclude_unset=True),
            )
        else:
            check_user_rights(current_user=current_user, db_obj=db_obj, rules=USER_RULES, schema=obj_in)

        logger.info(USER_PERFORM_UPDATE_MESSAGE.format(username=current_user.username, user_id=db_obj.id))

        for field in USER_UNIQUE_FIELDS:
            await check_duplicate(
                session=self._session,
                model=User,
                field_name=field,
                value=getattr(obj_in, field),
                obj_id=db_obj.id,
            )

        updated_obj = UserDB(
            **obj_in.model_dump(exclude={'password'}, exclude_none=True, exclude_unset=True),
            updated_at=utcnow(),
        )

        if obj_in.password is not None:
            updated_obj.password_hash = get_password_hash(obj_in.password)

        deactivating = is_deactivation_transition(
            current_is_active=db_obj.is_active, requested_is_active=obj_in.is_active
        )
        canceled_ids: list[int] = []
        try:
            if deactivating:
                canceled_ids = await self._booking_service.cancel_future_bookings(user_id=db_obj.id)

            user = await self._crud.update(db_obj=db_obj, obj_in=updated_obj, session=self._session)
            await self._session.commit()
        except SQLAlchemyError:
            await self._session.rollback()
            logger.exception(INTERNAL_DATABASE_ERROR_MESSAGE)
            raise

        logger.info(USER_SUCCESSFUL_UPDATE_MESSAGE.format(username=user.username))
        if canceled_ids:
            await notify_canceled_bookings(canceled_ids, actor=current_user)
        if deactivating and user.email:
            await notify_user_deactivated(user.id, len(canceled_ids))
        return user

    async def get_by_id(self, current_user: User, user_id: int | None = None) -> User:
        """Check User rights and retrieve User by his id if he exist."""
        if user_id is None:
            user_id = current_user.id

        logger.info(USER_PERFORM_GET_MESSAGE.format(username=current_user.username, user_id=user_id))
        return await get_object_or_error(
            session=self._session, crud=self._crud, obj_id=user_id, is_active=None
        )

    async def get_list(self, current_user: User) -> list[User]:
        """Check User rights and return list of users to trusted User."""
        logger.info(USER_PERFORM_GET_LIST_MESSAGE.format(username=current_user.username))
        return list(await user_crud.get_multi(session=self._session, is_active=None))

    async def authenticate(self, schema: AuthData) -> TokenData:
        """Authenticate user by it login."""
        schema_data = schema.model_dump()

        user = await self._crud.get_by_email_or_phone(
            login=schema.login, session=self._session, is_active=True
        )
        if user is None:
            raise UnprocessableError

        if verify_password(schema_data['password'], user.password_hash):
            data = {'sub': str(user.id)}
            return TokenData(access_token=create_access_token(data))

        raise UnprocessableError
