from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.base import utcnow
from src.models.task import Task, TaskPriority, TaskStatus


class TaskRepository:
    """Читает и изменяет задачи в сессии, переданной UnitOfWork."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def add(self, task: Task) -> None:
        self._session.add(task)

    async def get(self, task_id: int, owner_id: int | None, *, lock: bool = False) -> Task | None:
        """Ищет задачу в области владельца и при lock=True блокирует найденную строку."""
        query = select(Task).where(Task.id == task_id)
        if owner_id is not None:
            query = query.where(Task.user_id == owner_id)
        if lock:
            query = query.with_for_update()
        return await self._session.scalar(query)

    async def list_page(
        self,
        owner_id: int | None,
        *,
        limit: int,
        offset: int,
        status: TaskStatus | None = None,
        priority: TaskPriority | None = None,
        overdue: bool | None = None,
    ) -> tuple[Sequence[Task], int]:
        """Возвращает страницу в порядке убывания ID и число записей по тем же фильтрам."""
        filters = [Task.user_id == owner_id] if owner_id is not None else []
        if status is not None:
            filters.append(Task.status == status)
        if priority is not None:
            filters.append(Task.priority == priority)
        if overdue is not None:
            is_overdue = (Task.deadline < utcnow()) & (Task.status != TaskStatus.DONE)
            filters.append(is_overdue if overdue else ~is_overdue)

        # Подсчёт и страница используют одни условия и один момент времени.
        total_query = select(func.count()).select_from(Task).where(*filters)
        total = await self._session.scalar(total_query) or 0
        if offset >= total:
            return [], total
        page_query = (
            select(Task).where(*filters).order_by(Task.id.desc()).limit(limit).offset(offset)
        )
        return (await self._session.scalars(page_query)).all(), total

    async def delete(self, task: Task) -> None:
        await self._session.delete(task)
