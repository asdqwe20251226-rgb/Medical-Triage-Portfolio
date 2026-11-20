import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  server: {
    port: 5173,
    strictPort: true,
    host: '0.0.0.0',
    proxy: {
      // 开发模式下，/api 请求转发到 FastAPI 后端，避免跨域
      '/api': {
        target: process.env.API_PROXY_TARGET || 'http://127.0.0.1:8018',
        changeOrigin: true
      }
    }
  }
})
