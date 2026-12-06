import { Alert, Modal } from 'antd'
import { useState } from 'react'

import type { Task } from '@/entities/task'
import { apiError, tasksApi } from '@/shared/api'
import styles from './DeleteTaskDialog.module.scss'

interface DeleteTaskDialogProps {
  task: Task
  onClose: () => void
  /** Вызывается после того, как API подтвердит удаление. */
  onDeleted: () => void
}

/** Запрашивает подтверждение удаления и оставляет диалог открытым при ошибке API. */
export function DeleteTaskDialog({ task, onClose, onDeleted }: DeleteTaskDialogProps) {
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState<string>()

  async function deleteTask() {
    setDeleting(true)
    setError(undefined)
    try {
      await tasksApi.deleteTaskTasksTaskIdDelete(task.id)
      onDeleted()
    } catch (requestError) {
      setError(apiError(requestError, 'Не удалось удалить задачу.'))
    } finally {
      setDeleting(false)
    }
  }

  return (
    <Modal
      open
      title="Удалить задачу?"
      okText="Удалить"
      cancelText="Отмена"
      okButtonProps={{ danger: true }}
      cancelButtonProps={{ disabled: deleting }}
      onCancel={onClose}
      onOk={deleteTask}
      confirmLoading={deleting}
      closable={!deleting}
      keyboard={!deleting}
      maskClosable={!deleting}
    >
      <p className={styles.description}>Задача «{task.title}» будет удалена.</p>
      {error && <Alert type="error" showIcon message={error} />}
    </Modal>
  )
}
