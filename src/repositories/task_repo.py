from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.task import Task


class TaskRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def add(self, task: Task) -> None:
        self._session.add(task)

    async def get(self, task_id: int, owner_id: int | None, *, lock: bool = False) -> Task | None:
        query = select(Task).where(Task.id == task_id)
        if owner_id is not None:
            query = query.where(Task.user_id == owner_id)
        if lock:
            query = query.with_for_update()
        return await self._session.scalar(query)

    async def list_page(
        self, owner_id: int | None, *, limit: int, offset: int
    ) -> tuple[Sequence[Task], int]:
        filters = [Task.user_id == owner_id] if owner_id is not None else []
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
