from typing import Annotated

from fastapi import APIRouter, Path, Query, status

from src.api.dependencies import CurrentUser, TaskServiceDep
from src.api.schemas.task import TaskCreate, TaskPage, TaskResponse, TaskUpdate
from src.models.task import Task, TaskPriority, TaskStatus


router = APIRouter(prefix="/tasks", tags=["tasks"])
TaskId = Annotated[int, Path(ge=1, le=2_147_483_647)]
PageLimit = Annotated[int, Query(ge=1, le=100)]
PageOffset = Annotated[int, Query(ge=0)]


@router.post("", response_model=TaskResponse)
async def create_task(data: TaskCreate, user: CurrentUser, tasks: TaskServiceDep) -> Task:
    return await tasks.create(user, **data.model_dump())


@router.get("", response_model=TaskPage)
async def list_tasks(
    user: CurrentUser,
    tasks: TaskServiceDep,
    limit: PageLimit = 20,
    offset: PageOffset = 0,
    status: Annotated[TaskStatus | None, Query()] = None,
    priority: Annotated[TaskPriority | None, Query()] = None,
    overdue: Annotated[bool | None, Query()] = None,
) -> TaskPage:
    items, total = await tasks.list(
        user, limit=limit, offset=offset, status=status, priority=priority, overdue=overdue
    )
    return TaskPage(
        items=[TaskResponse.model_validate(task) for task in items],
        total=total,
        limit=limit,
        offset=offset,
    )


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
