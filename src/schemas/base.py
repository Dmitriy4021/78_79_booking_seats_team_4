from pydantic import BaseModel, ConfigDict


class BaseSchema(BaseModel):
    """Common configuration for Pydantic schemas."""

    model_config = ConfigDict(extra='forbid')
