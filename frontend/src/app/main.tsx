import { ConfigProvider } from 'antd';
import ruRU from 'antd/locale/ru_RU';
import 'antd/dist/reset.css';
import 'dayjs/locale/ru';
import { createRoot } from 'react-dom/client';

import { App } from './ui/App/App';

createRoot(document.getElementById('root')!).render(
  <ConfigProvider
    locale={ruRU}
    theme={{
      token: {
        colorPrimary: '#4f46e5',
        colorText: '#19233c',
        colorTextSecondary: '#58637a',
        borderRadius: 8,
        controlHeight: 40,
        fontFamily: 'Inter, "Segoe UI", system-ui, sans-serif',
      },
    }}
  >
    <App />
  </ConfigProvider>,
);
