import { resolve } from 'node:path'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  define: { 'process.env.NODE_ENV': JSON.stringify('production') },
  build: {
    lib: {
      entry: resolve(__dirname, 'src/main.tsx'),
      formats: ['es'],
      fileName: () => 'console.js',
      cssFileName: 'console',
    },
    outDir: resolve(__dirname, '../static/stageshow'),
    emptyOutDir: false,
    cssCodeSplit: false,
    rollupOptions: {
      output: { assetFileNames: 'console.[ext]' },
    },
  },
})
