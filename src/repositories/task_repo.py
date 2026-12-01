from collections.abc import Sequence

from sqlalchemy import select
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

    async def list(self, owner_id: int | None) -> Sequence[Task]:
        query = select(Task).order_by(Task.id.desc())
        if owner_id is not None:
            query = query.where(Task.user_id == owner_id)
        return (await self._session.scalars(query)).all()

    async def delete(self, task: Task) -> None:
        await self._session.delete(task)
