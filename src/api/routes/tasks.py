from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Path, status

from src.api.dependencies import CurrentUser, TaskServiceDep
from src.api.schemas.task import TaskCreate, TaskResponse, TaskUpdate
from src.models.task import Task


router = APIRouter(prefix="/tasks", tags=["tasks"])
TaskId = Annotated[int, Path(ge=1, le=2_147_483_647)]


@router.post("", response_model=TaskResponse)
async def create_task(data: TaskCreate, user: CurrentUser, tasks: TaskServiceDep) -> Task:
    return await tasks.create(user, **data.model_dump())


@router.get("", response_model=list[TaskResponse])
async def list_tasks(user: CurrentUser, tasks: TaskServiceDep) -> Sequence[Task]:
    return await tasks.list(user)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: TaskId, user: CurrentUser, tasks: TaskServiceDep) -> Task:
    return await tasks.get(user, task_id)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: TaskId, data: TaskUpdate, user: CurrentUser, tasks: TaskServiceDep
) -> Task:
    return await tasks.update(user, task_id, **data.model_dump(exclude_unset=True))


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: TaskId, user: CurrentUser, tasks: TaskServiceDep) -> None:
    await tasks.delete(user, task_id)
