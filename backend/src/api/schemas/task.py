from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints, field_validator

from src.models.task import TaskPriority, TaskStatus


def _normalize_deadline(value: datetime) -> datetime:
    """Приводит срок к UTC без часового пояса для хранения в базе."""
    if value.tzinfo is None:
        return value
    try:
        return value.astimezone(UTC).replace(tzinfo=None)
    except OverflowError as error:
        raise ValueError("Срок выходит за допустимый диапазон дат в UTC") from error


TaskTitle = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200, pattern=r"^[^\x00]*$")
]
TaskDescription = Annotated[str, StringConstraints(pattern=r"^[^\x00]*$")]
TaskDeadline = Annotated[datetime, AfterValidator(_normalize_deadline)]


class TaskCreate(BaseModel):
    """Поля новой задачи с необязательным сроком и владельцем."""

    model_config = ConfigDict(extra="forbid")

    title: TaskTitle
    description: TaskDescription = ""
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.MEDIUM
    deadline: TaskDeadline | None = None
    user_id: int | None = None


class TaskUpdate(BaseModel):
    """Поля для частичного обновления. Пропущенные поля сохраняют свои значения."""

    model_config = ConfigDict(extra="forbid")

    title: TaskTitle | None = None
    description: TaskDescription | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    deadline: TaskDeadline | None = None

    @field_validator("title", "description", "status", "priority", "deadline", mode="before")
    @classmethod
    def reject_null(cls, value: object) -> object:
        """Отклоняет явное значение null в переданном поле."""
        if value is None:
            raise ValueError("Поле можно пропустить, но нельзя передать null")
        return value


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    status: TaskStatus
    priority: TaskPriority
    deadline: datetime
    user_id: int
    created_at: datetime
    updated_at: datetime


class TaskPage(BaseModel):
    """Страница задач с общим количеством записей, соответствующих фильтрам."""

    items: list[TaskResponse]
    total: int
    limit: int
    offset: int
