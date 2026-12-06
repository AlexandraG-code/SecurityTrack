import { SafetyCertificateOutlined } from '@ant-design/icons';

import { AuthForm } from '@/features/auth';
import { Brand } from '@/shared/ui/Brand';
import styles from './AuthPage.module.scss'

/** Страница для пользователей без активной сессии с общей формой входа и регистрации. */
export function AuthPage() {
  return (
    <main className={styles.authPage}>
      <div className={styles.authLayout}>
        <aside className={styles.authIntro}>
          <Brand />
          <div className={styles.authIllustration} aria-hidden="true"><SafetyCertificateOutlined /></div>
          <p>Трекер устранения<br />уязвимостей</p>
        </aside>
        <section className={styles.authFormPanel} aria-labelledby="auth-heading">
          <AuthForm />
        </section>
      </div>
    </main>
  );
}
