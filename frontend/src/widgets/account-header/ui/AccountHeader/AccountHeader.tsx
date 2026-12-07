import { useState } from 'react';
import { LogoutOutlined, TeamOutlined, UserOutlined } from '@ant-design/icons';
import { Avatar, Button, Tag } from 'antd';

import { useAuthStore } from '@/entities/session';
import { UserManagementDrawer } from '@/features/manage-users';
import { Role } from '@/shared/api';
import { Brand } from '@/shared/ui/Brand';
import styles from './AccountHeader.module.scss';

export function AccountHeader() {
  const { user, logout } = useAuthStore();
  const [managingUsers, setManagingUsers] = useState(false);
  if (!user) return null;
  const isAdmin = user.role === Role.ADMIN;

  return (
    <header className={styles.topbar}>
      <div className={styles.topbarInner}>
        <Brand />
        <div className={styles.account}>
          <Avatar size={34} icon={<UserOutlined />} className={styles.accountAvatar} />
          <span className={styles.accountName} title={user.email}>{user.name}</span>
          <Tag className={styles.role} color={isAdmin ? 'purple' : undefined}>{user.role}</Tag>
          {isAdmin && (
            <Button icon={<TeamOutlined />} onClick={() => setManagingUsers(true)}>Пользователи</Button>
          )}
          <Button icon={<LogoutOutlined />} onClick={logout}>Выйти</Button>
        </div>
      </div>
      {isAdmin && managingUsers && (
        <UserManagementDrawer currentUserId={user.id} onClose={() => setManagingUsers(false)} />
      )}
    </header>
  );
}
