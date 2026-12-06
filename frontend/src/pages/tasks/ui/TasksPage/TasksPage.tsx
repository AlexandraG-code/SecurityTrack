import { DeleteOutlined, EditOutlined, PlusOutlined } from '@ant-design/icons'
import { Alert, Button, Empty, Pagination, Select, Table, Tag, Tooltip } from 'antd'
import type { TableColumnsType } from 'antd'
import { useEffect, useState } from 'react'

import type { Task, TaskPriority, TaskStatus } from '@/entities/task'
import { localDeadline, priorityLabels, priorityOptions, statusLabels, statusOptions, useTaskStore } from '@/entities/task'
import { DeleteTaskDialog } from '@/features/delete-task'
import { TaskEditor } from '@/features/edit-task'
import styles from './TasksPage.module.scss'

interface TaskQuery {
  page: number
  pageSize: number
  status?: TaskStatus
  priority?: TaskPriority
  overdue?: boolean
}

type Editor = { mode: 'create' } | { mode: 'edit'; task: Task }

const statusColors: Record<TaskStatus, string> = {
  pending: 'default',
  in_progress: 'blue',
  done: 'green',
}

const priorityColors: Record<TaskPriority, string> = {
  low: 'default',
  medium: 'gold',
  high: 'red',
}

const overdueOptions = [
  { value: 'overdue', label: 'Просроченные' },
  { value: 'on_time', label: 'Без просрочки' },
]

/** Показывает доступные пользователю задачи с серверной пагинацией и фильтрами. */
export function TasksPage() {
  const { items, total, loading, error, load, reset } = useTaskStore()
  const [query, setQuery] = useState<TaskQuery>({ page: 1, pageSize: 20 })
  const [editor, setEditor] = useState<Editor | null>(null)
  const [taskToDelete, setTaskToDelete] = useState<Task | null>(null)

  const hasFilters = Boolean(query.status || query.priority || query.overdue !== undefined)

  useEffect(() => reset, [reset])

  useEffect(() => {
    let active = true
    async function loadPage() {
      const { page, pageSize, ...filters } = query
      await load({ ...filters, limit: pageSize, offset: (page - 1) * pageSize })
      if (active) {
        const { error: loadError, total: taskCount } = useTaskStore.getState()
        const lastPage = Math.max(1, Math.ceil(taskCount / pageSize))
        // После удаления последней задачи на странице возвращаемся на ближайшую доступную.
        if (!loadError && page > lastPage) {
          setQuery({ ...query, page: lastPage })
        }
      }
    }
    void loadPage()
    return () => {
      active = false
    }
  }, [load, query])

  function onTaskSaved() {
    setQuery((current) => ({ ...current, page: editor?.mode === 'create' ? 1 : current.page }))
    setEditor(null)
  }

  const columns: TableColumnsType<Task> = [
    {
      title: 'Задача',
      key: 'title',
      render: (_, task) => (
        <div>
          <strong className={styles.taskTitle} title={task.title}>{task.title}</strong>
          {task.description && (
            <div className={styles.taskDescription} title={task.description}>{task.description}</div>
          )}
        </div>
      ),
    },
    {
      title: 'Статус',
      width: 140,
      key: 'status',
      render: (_, task) => <Tag color={statusColors[task.status]}>{statusLabels[task.status]}</Tag>,
    },
    {
      title: 'Приоритет',
      width: 124,
      key: 'priority',
      render: (_, task) => <Tag color={priorityColors[task.priority]}>{priorityLabels[task.priority]}</Tag>,
    },
    {
      title: 'Срок исправления',
      width: 170,
      key: 'deadline',
      render: (_, task) => {
        const deadline = localDeadline(task.deadline)
        const overdue = task.status !== 'done' && deadline.isBefore()
        return (
          <div className={overdue ? `${styles.taskDeadline} ${styles.taskDeadlineOverdue}` : styles.taskDeadline}>
            <time dateTime={deadline.toISOString()}>{deadline.format('DD.MM.YYYY HH:mm')}</time>
            {overdue && <span>Просрочена</span>}
          </div>
        )
      },
    },
    {
      title: 'Действия',
      width: 106,
      key: 'actions',
      render: (_, task) => (
        <div className={styles.taskActions}>
          <Tooltip title="Редактировать">
            <Button
              type="text"
              icon={<EditOutlined />}
              aria-label={`Редактировать задачу «${task.title}»`}
              onClick={() => setEditor({ mode: 'edit', task })}
            />
          </Tooltip>
          <Tooltip title="Удалить">
            <Button
              type="text"
              danger
              icon={<DeleteOutlined />}
              aria-label={`Удалить задачу «${task.title}»`}
              onClick={() => setTaskToDelete(task)}
            />
          </Tooltip>
        </div>
      ),
    },
  ]

  return (
    <section aria-labelledby="tasks-heading">
      <div className={styles.tasksHeading}>
        <h1 id="tasks-heading">Задачи</h1>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setEditor({ mode: 'create' })}>
          Новая задача
        </Button>
      </div>

      <div className={styles.tasksPanel}>
        <div className={styles.tasksFilters}>
          <Select<TaskStatus>
            className={styles.tasksFilter}
            aria-label="Фильтр по статусу"
            placeholder="Все статусы"
            allowClear
            options={statusOptions}
            value={query.status}
            onChange={(status) => setQuery({ ...query, page: 1, status })}
          />
          <Select<TaskPriority>
            className={styles.tasksFilter}
            aria-label="Фильтр по приоритету"
            placeholder="Все приоритеты"
            allowClear
            options={priorityOptions}
            value={query.priority}
            onChange={(priority) => setQuery({ ...query, page: 1, priority })}
          />
          <Select<'overdue' | 'on_time' | undefined>
            className={styles.tasksFilter}
            aria-label="Фильтр по сроку"
            placeholder="Все сроки"
            allowClear
            options={overdueOptions}
            value={query.overdue === undefined ? undefined : query.overdue ? 'overdue' : 'on_time'}
            onChange={(value) => setQuery({
              ...query,
              page: 1,
              overdue: value === undefined ? undefined : value === 'overdue',
            })}
          />
          {hasFilters && (
            <Button type="text" onClick={() => setQuery({ page: 1, pageSize: query.pageSize })}>
              Сбросить
            </Button>
          )}
        </div>

        {error ? (
          <Alert
            className={styles.tasksError}
            type="error"
            showIcon
            message={error}
            action={<Button size="small" onClick={() => setQuery({ ...query })}>Повторить</Button>}
          />
        ) : (
          <>
            <Table<Task>
              className={styles.tasksTable}
              rowKey="id"
              columns={columns}
              dataSource={items}
              loading={loading}
              pagination={false}
              scroll={{ x: 760 }}
              locale={{
                emptyText: loading ? 'Загрузка задач' : (
                  <Empty
                    image={Empty.PRESENTED_IMAGE_SIMPLE}
                    description={hasFilters ? 'По выбранным фильтрам задач нет' : 'Задач пока нет'}
                  />
                ),
              }}
            />
            <div className={styles.tasksFooter}>
              <span aria-live="polite">Задач в списке — {total}</span>
              <Pagination
                current={query.page}
                pageSize={query.pageSize}
                total={total}
                pageSizeOptions={[10, 20, 50, 100]}
                showSizeChanger={total > 10}
                hideOnSinglePage={total <= 10}
                onChange={(page, pageSize) => setQuery({
                  ...query,
                  page: query.pageSize === pageSize ? page : 1,
                  pageSize,
                })}
              />
            </div>
          </>
        )}
      </div>

      {editor && (
        <TaskEditor
          task={editor.mode === 'edit' ? editor.task : undefined}
          onClose={() => setEditor(null)}
          onSaved={onTaskSaved}
        />
      )}

      {taskToDelete && (
        <DeleteTaskDialog
          task={taskToDelete}
          onClose={() => setTaskToDelete(null)}
          onDeleted={() => {
            setTaskToDelete(null)
            setQuery((current) => ({ ...current }))
          }}
        />
      )}
    </section>
  )
}
