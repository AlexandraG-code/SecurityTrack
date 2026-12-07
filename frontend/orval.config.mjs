import { defineConfig } from 'orval';

export default defineConfig({
  securitytrack: {
    input: {
      target: process.env.OPENAPI_INPUT || 'http://127.0.0.1:8000/openapi.json',
      filters: { tags: ['auth', 'tasks', 'admin'] },
    },
    output: {
      target: './src/shared/api/generated/securitytrack.ts',
      mode: 'tags',
      schemas: './src/shared/api/generated/model',
      clean: true,
      client: 'axios',
    },
  },
});
