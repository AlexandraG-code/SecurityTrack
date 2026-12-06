import { Alert, Col, DatePicker, Form, Input, Modal, Row, Select } from 'antd'
import type { Dayjs } from 'dayjs'
import { useState } from 'react'

import { localDeadline, priorityOptions, statusOptions } from '@/entities/task'
import type { Task, TaskInput } from '@/entities/task'
import { apiError, tasksApi } from '@/shared/api'
import type { TaskUpdate } from '@/shared/api'
import styles from './TaskEditor.module.scss'

type EditorValues = Omit<TaskInput, 'deadline'> & { deadline?: Dayjs | null }

interface TaskEditorProps {
  /** Исходная задача для редактирования. Если её нет, форма создаёт новую. */
  task?: Task
  onClose: () => void
  /** Вызывается после сохранения, чтобы страница могла обновить список. */
  onSaved: () => void
}

/** Создаёт задачу или отправляет в API только поля, которые менялись при редактировании. */
export function TaskEditor({ task, onClose, onSaved }: TaskEditorProps) {
  const [form] = Form.useForm<EditorValues>()
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string>()
  const initialDeadline = task ? localDeadline(task.deadline) : undefined

  async function save(values: EditorValues) {
    setSaving(true)
    setError(undefined)
    try {
      const { deadline, ...fields } = values
      const title = fields.title.trim()
      const newDeadline = deadline && deadline.valueOf() !== initialDeadline?.valueOf()
        ? deadline.toISOString()
        : undefined
      if (task) {
        const changes: TaskUpdate = {}
        if (title !== task.title) changes.title = title
        if (fields.description !== task.description) changes.description = fields.description
        if (fields.status !== task.status) changes.status = fields.status
        if (fields.priority !== task.priority) changes.priority = fields.priority
        if (newDeadline) changes.deadline = newDeadline
        if (Object.keys(changes).length) await tasksApi.updateTaskTasksTaskIdPut(task.id, changes)
      } else {
        await tasksApi.createTaskTasksPost({ ...fields, title, deadline: newDeadline })
      }
      onSaved()
    } catch (requestError) {
      setError(apiError(requestError, 'Не удалось сохранить задачу'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal
      open
      title={task ? 'Редактировать задачу' : 'Новая задача'}
      okText={task ? 'Сохранить' : 'Создать задачу'}
      cancelText="Отмена"
      onOk={() => form.submit()}
      onCancel={onClose}
      confirmLoading={saving}
      closable={!saving}
      keyboard={!saving}
      maskClosable={!saving}
      cancelButtonProps={{ disabled: saving }}
      width={560}
    >
      <Form<EditorValues>
        form={form}
        layout="vertical"
        disabled={saving}
        initialValues={{
          title: task?.title ?? '',
          description: task?.description ?? '',
          status: task?.status ?? 'pending',
          priority: task?.priority ?? 'medium',
          deadline: initialDeadline,
        }}
        onFinish={save}
      >
        {error && <Alert className={styles.taskFormError} type="error" showIcon message={error} />}
        <Form.Item
          name="title"
          label="Название"
          rules={[
            { required: true, whitespace: true, message: 'Введите название задачи' },
            {
              validator: async (_, value?: string) => {
                if (value && Array.from(value.trim()).length > 200) {
                  throw new Error('До 200 символов')
                }
              },
            },
          ]}
        >
          <Input autoFocus placeholder="Кратко опишите задачу" />
        </Form.Item>
        <Form.Item name="description" label="Описание">
          <Input.TextArea autoSize={{ minRows: 3, maxRows: 8 }} />
        </Form.Item>
        <Row gutter={16}>
          <Col xs={24} sm={12}>
            <Form.Item name="status" label="Статус">
              <Select options={statusOptions} />
            </Form.Item>
          </Col>
          <Col xs={24} sm={12}>
            <Form.Item name="priority" label="Приоритет">
              <Select options={priorityOptions} />
            </Form.Item>
          </Col>
        </Row>
        <Form.Item
          name="deadline"
          label="Срок исправления"
          extra={task ? undefined : 'Если срок не указан, он рассчитывается по приоритету.'}
          rules={task ? [{ required: true, message: 'Укажите срок исправления' }] : undefined}
        >
          <DatePicker
            showTime={{ format: 'HH:mm' }}
            format="DD.MM.YYYY HH:mm"
            allowClear={!task}
            placeholder="Выберите дату и время"
            style={{ width: '100%' }}
          />
        </Form.Item>
      </Form>
    </Modal>
  )
}
