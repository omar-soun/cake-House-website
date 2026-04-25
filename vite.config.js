import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react({
      babel: {
        plugins: [['babel-plugin-react-compiler']],
      },
    }),
  ],
  build: {
    cssCodeSplit: true,
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (!id.includes('node_modules')) return;
          if (
            id.includes('/react/')
            || id.includes('/react-dom/')
            || id.includes('/react-router/')
            || id.includes('/react-router-dom/')
          ) return 'framework';
          if (id.includes('@mui/')) return 'vendor-mui';
          if (id.includes('react-toastify')) return 'vendor-toast';
          if (id.includes('framer-motion')) return 'vendor-motion';
          if (id.includes('lucide-react')) return 'vendor-icons';
          if (id.includes('@stripe/')) return 'vendor-stripe';
        },
      },
    },
  },
})
