import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const target = { target: 'http://127.0.0.1:8000', changeOrigin: true }
// Some pages and API paths share a name (/portfolio). A page load asks for HTML, so give it the app.
const api = { ...target, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) }

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // Same-origin requests from the dev server → FastAPI (no browser CORS issues)
      '/analyze': api,
      '/auth': api,
      '/watchlists': api,
      '/dashboard': api,
      '/stocks': api,
      '/alerts': api,
      '/portfolio': api,
      '/compare': api,
      '/assistant': api,
      '/prediction': api,
      '/intraday': api,
      '/breakout': api,
      '/health': target,
      '/docs': target,
      '/openapi.json': target,
      '/ws': { ...target, ws: true },
    },
  },
})
