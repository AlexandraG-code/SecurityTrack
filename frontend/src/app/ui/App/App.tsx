import { useEffect } from 'react';

import { useAuthStore } from '@/entities/session';
import { AuthPage } from '@/pages/auth';
import { TasksPage } from '@/pages/tasks';
import { AccountHeader } from '@/widgets/account-header';
import styles from './App.module.scss'

/** Показывает форму входа, пока сессия восстанавливается, и открывает задачи после загрузки профиля. */
export function App() {
  const user = useAuthStore((state) => state.user);
  const restore = useAuthStore((state) => state.restore);

  useEffect(() => {
    void restore();
  }, [restore]);

  if (!user) return <AuthPage />;

  return (
    <>
      <AccountHeader />
      <main className={styles.workspace}>
        <TasksPage />
      </main>
    </>
  );
}
