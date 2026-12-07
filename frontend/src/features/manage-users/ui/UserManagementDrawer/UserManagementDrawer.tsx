import { useEffect, useState } from 'react';
import { Alert, Button, Drawer, Select, Table } from 'antd';

import { adminApi, apiError, Role } from '@/shared/api';
import type { UserResponse } from '@/shared/api';

const roleOptions = [
  { value: Role.USER, label: 'Пользователь (USER)' },
  { value: Role.ADMIN, label: 'Администратор (ADMIN)' },
];

interface UserManagementDrawerProps {
  currentUserId: number;
  onClose: () => void;
}

export function UserManagementDrawer({ currentUserId, onClose }: UserManagementDrawerProps) {
  const [users, setUsers] = useState<UserResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string>();
  const [loadAttempt, setLoadAttempt] = useState(0);
  const [savingUserId, setSavingUserId] = useState<number>();
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string }>();

  useEffect(() => {
    const request = new AbortController();
    void adminApi.listUsersAdminUsersGet({ signal: request.signal })
      .then(({ data }) => setUsers(data))
      .catch((error: unknown) => {
        if (!request.signal.aborted) {
          setLoadError(apiError(error, 'Не удалось загрузить список пользователей.'));
        }
      })
      .finally(() => {
        if (!request.signal.aborted) setLoading(false);
      });

    return () => request.abort();
  }, [loadAttempt]);

  function retryLoading() {
    setLoadError(undefined);
    setLoading(true);
    setLoadAttempt((attempt) => attempt + 1);
  }

  async function changeRole(userId: number, role: Role) {
    setSavingUserId(userId);
    setFeedback(undefined);
    try {
      const { data: updated } = await adminApi.updateUserRoleAdminUsersUserIdRolePut(userId, { role });
      setUsers((current) => current.map((user) => user.id === updated.id ? updated : user));
      setFeedback({ type: 'success', message: `Роль пользователя ${updated.email} обновлена.` });
    } catch (error) {
      setFeedback({ type: 'error', message: apiError(error, 'Не удалось изменить роль.') });
    } finally {
      setSavingUserId(undefined);
    }
  }

  return (
    <Drawer title="Пользователи" width="min(100%, 720px)" open onClose={onClose}>
      {loadError ? (
        <Alert
          type="error"
          showIcon
          message={loadError}
          action={<Button onClick={retryLoading}>Повторить</Button>}
        />
      ) : (
        <>
          {feedback && <Alert showIcon type={feedback.type} message={feedback.message} />}
          <Table<UserResponse>
            rowKey="id"
            loading={loading}
            dataSource={users}
            pagination={users.length > 10 ? { pageSize: 10, showSizeChanger: false } : false}
            scroll={{ x: 540 }}
            columns={[
              { title: 'Имя', dataIndex: 'name', ellipsis: true },
              { title: 'Email', dataIndex: 'email', ellipsis: true },
              {
                title: 'Роль',
                key: 'role',
                width: 220,
                render: (_, user) => user.id === currentUserId ? (
                  <span>{user.role} (вы)</span>
                ) : (
                  <Select<Role>
                    aria-label={`Роль пользователя ${user.email}`}
                    options={roleOptions}
                    value={user.role}
                    disabled={savingUserId !== undefined}
                    loading={savingUserId === user.id}
                    onChange={(role) => void changeRole(user.id, role)}
                  />
                ),
              },
            ]}
          />
        </>
      )}
    </Drawer>
  );
}
