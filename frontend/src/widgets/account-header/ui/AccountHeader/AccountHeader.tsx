import { LogoutOutlined, UserOutlined } from '@ant-design/icons';
import { Avatar, Button } from 'antd';

import { useAuthStore } from '@/entities/session';
import { Brand } from '@/shared/ui/Brand';
import styles from './AccountHeader.module.scss'

/**
 * Показывает имя пользователя и кнопку выхода. Берёт профиль и действие выхода из хранилища сессии.
 *
 * @returns Шапка рабочего пространства или `null`, если профиль ещё не загружен или сессия завершена.
 */
export function AccountHeader() {
  const { user, logout } = useAuthStore();
  if (!user) return null;

  return (
    <header className={styles.topbar}>
      <div className={styles.topbarInner}>
        <Brand />
        <div className={styles.account}>
          <Avatar size={34} icon={<UserOutlined />} className={styles.accountAvatar} />
          <span className={styles.accountName} title={user.email}>{user.name}</span>
          <Button icon={<LogoutOutlined />} onClick={logout}>Выйти</Button>
        </div>
      </div>
    </header>
  );
}
