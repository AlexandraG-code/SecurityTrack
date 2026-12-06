import { LockOutlined, MailOutlined, UserOutlined } from '@ant-design/icons';
import { Alert, Button, Form, Input } from 'antd';
import { useState } from 'react';

import { useAuthStore } from '@/entities/session';
import { apiError } from '@/shared/api';
import type { RegisterRequest } from '@/shared/api';
import styles from './AuthForm.module.scss'

/** После регистрации переключает форму на вход и оставляет введённый email. */
export function AuthForm() {
  const login = useAuthStore((state) => state.login);
  const register = useAuthStore((state) => state.register);
  const restore = useAuthStore((state) => state.restore);
  const restoreError = useAuthStore((state) => state.restoreError);
  const [form] = Form.useForm<RegisterRequest>();
  const [registering, setRegistering] = useState(false);
  const [working, setWorking] = useState(false);
  const [registered, setRegistered] = useState(false);
  const [error, setError] = useState<string>();
  const feedback = error ?? restoreError;

  async function submit(values: RegisterRequest) {
    setWorking(true);
    setError(undefined);
    setRegistered(false);

    const email = values.email.trim();
    try {
      if (registering) {
        await register({ name: values.name.trim(), email, password: values.password });
        form.resetFields(['password']);
        setRegistering(false);
        setRegistered(true);
      } else {
        await login({ email, password: values.password });
      }
    } catch (requestError) {
      setError(apiError(requestError, registering ? 'Не удалось создать аккаунт.' : 'Не удалось войти.'));
    } finally {
      setWorking(false);
    }
  }

  function switchMode() {
    form.resetFields(['password', 'name']);
    setError(undefined);
    setRegistered(false);
    setRegistering(!registering);
  }

  return (
    <div className={styles.authFormContent}>
      <h1 id="auth-heading">{registering ? 'Регистрация' : 'Вход в аккаунт'}</h1>
      {registered && (
        <Alert className={styles.authFeedback} type="success" showIcon message="Аккаунт создан. Войдите с вашим паролем." />
      )}
      {feedback && (
        <Alert
          className={styles.authFeedback}
          type="error"
          showIcon
          message={feedback}
          action={!error && (
            <Button size="small" disabled={working} onClick={() => void restore()}>Повторить</Button>
          )}
        />
      )}
      <Form
        form={form}
        layout="vertical"
        size="large"
        requiredMark={false}
        disabled={working}
        onFinish={submit}
      >
        {registering && (
          <Form.Item
            name="name"
            label="Имя"
            rules={[{ required: true, whitespace: true, message: 'Укажите имя.' }]}
          >
            <Input prefix={<UserOutlined />} autoComplete="name" maxLength={100} />
          </Form.Item>
        )}
        <Form.Item
          name="email"
          label="Электронная почта"
          rules={[
            { required: true, message: 'Укажите электронную почту.' },
            { type: 'email', transform: (value: string) => value.trim(), message: 'Проверьте адрес почты.' },
          ]}
        >
          <Input prefix={<MailOutlined />} inputMode="email" autoComplete="email" />
        </Form.Item>
        <Form.Item
          name="password"
          label="Пароль"
          extra={registering ? 'Минимум 8 символов' : undefined}
          rules={[
            { required: true, message: 'Введите пароль.' },
            ...(registering ? [{
              validator: (_: unknown, password?: string) => {
                if (password && [...password].length < 8) {
                  return Promise.reject(new Error('Введите не менее 8 символов.'));
                }
                if (password && new TextEncoder().encode(password).length > 72) {
                  return Promise.reject(new Error('Пароль должен занимать не более 72 байт.'));
                }
                return Promise.resolve();
              },
            }] : []),
          ]}
        >
          <Input.Password prefix={<LockOutlined />} autoComplete={registering ? 'new-password' : 'current-password'} />
        </Form.Item>
        <Button type="primary" htmlType="submit" block loading={working}>
          {registering ? 'Создать аккаунт' : 'Войти'}
        </Button>
      </Form>
      <div className={styles.authSwitch}>
        <span>{registering ? 'Уже есть аккаунт?' : 'Ещё нет аккаунта?'}</span>
        <Button type="link" disabled={working} onClick={switchMode}>
          {registering ? 'Войти' : 'Зарегистрироваться'}
        </Button>
      </div>
    </div>
  );
}
