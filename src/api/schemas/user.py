from datetime import datetime

from pydantic import BaseModel, ConfigDict

from src.models import Role


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str
    role: Role
    created_at: datetime
