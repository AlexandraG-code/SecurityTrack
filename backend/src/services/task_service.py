from collections.abc import Callable, Sequence
from datetime import datetime, timedelta
from typing import NotRequired, TypedDict, Unpack

from src.models.base import utcnow
from src.models.task import Task, TaskPriority, TaskStatus
from src.models.user import Role, User
from src.services.errors import TaskNotFound, TaskOwnerForbidden, UserNotFound
from src.utils.unit_of_work import UnitOfWork


DEADLINE_DAYS = {
    TaskPriority.HIGH: 7,
    TaskPriority.MEDIUM: 30,
    TaskPriority.LOW: 90,
}
TaskCreatedNotifier = Callable[[str, str, TaskPriority, datetime], None]


class TaskChanges(TypedDict, total=False):
    title: str
    description: str
    status: TaskStatus
    priority: TaskPriority
    deadline: datetime


class TaskFields(TypedDict):
    title: str
    description: str
    status: TaskStatus
    priority: TaskPriority
    deadline: NotRequired[datetime | None]


def _owner_scope(actor: User) -> int | None:
    """Ограничивает доступ по владельцу, оставляя администратору полный доступ."""
    return None if actor.role == Role.ADMIN else actor.id


class TaskService:
    """Управляет задачами и применяет правила доступа на основе роли и владельца."""

    def __init__(self, uow: UnitOfWork, on_task_created: TaskCreatedNotifier) -> None:
        self._uow = uow
        self._on_task_created = on_task_created

    async def create(
        self, actor: User, *, user_id: int | None = None, **fields: Unpack[TaskFields]
    ) -> Task:
        """Сохраняет задачу и планирует уведомление владельцу после commit."""
        owner_id = actor.id if user_id is None else user_id
        assigning_other = owner_id != actor.id
        if assigning_other and actor.role != Role.ADMIN:
            raise TaskOwnerForbidden

        async with self._uow as uow:
            owner = actor
            if assigning_other:
                # Столбец идентификатора в PostgreSQL имеет тип INTEGER.
                if not -(2**31) <= owner_id < 2**31:
                    raise UserNotFound
                owner = await uow.users.get(owner_id)
                if owner is None:
                    raise UserNotFound
            now = utcnow()
            if fields.get("deadline") is None:
                fields["deadline"] = now + timedelta(days=DEADLINE_DAYS[fields["priority"]])
            task = Task(**fields, user_id=owner_id, created_at=now, updated_at=now)
            uow.tasks.add(task)
            await uow.commit()
        self._on_task_created(owner.email, task.title, task.priority, task.deadline)
        return task

    async def list(
        self,
        actor: User,
        *,
        limit: int,
        offset: int,
        status: TaskStatus | None = None,
        priority: TaskPriority | None = None,
        overdue: bool | None = None,
    ) -> tuple[Sequence[Task], int]:
        """Возвращает доступные задачи на странице и общее количество после фильтрации."""
        async with self._uow as uow:
            return await uow.tasks.list_page(
                _owner_scope(actor),
                limit=limit,
                offset=offset,
                status=status,
                priority=priority,
                overdue=overdue,
            )

    async def get(self, actor: User, task_id: int) -> Task:
        async with self._uow as uow:
            return await self._require_task(uow, actor, task_id)

    async def update(self, actor: User, task_id: int, **changes: Unpack[TaskChanges]) -> Task:
        """Блокирует запись на время обновления и сохраняет переданные изменения."""
        async with self._uow as uow:
            task = await self._require_task(uow, actor, task_id, lock=True)
            for field, value in changes.items():
                setattr(task, field, value)
            task.updated_at = utcnow()
            await uow.commit()
        return task

    async def delete(self, actor: User, task_id: int) -> None:
        """Блокирует доступную запись на время удаления."""
        async with self._uow as uow:
            task = await self._require_task(uow, actor, task_id, lock=True)
            await uow.tasks.delete(task)
            await uow.commit()

    @staticmethod
    async def _require_task(
        uow: UnitOfWork, actor: User, task_id: int, *, lock: bool = False
    ) -> Task:
        """Сообщает об отсутствующей или недоступной задаче через TaskNotFound."""
        task = await uow.tasks.get(task_id, _owner_scope(actor), lock=lock)
        if task is None:
            raise TaskNotFound
        return task
