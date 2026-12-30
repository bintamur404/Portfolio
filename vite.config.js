import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The page is built as one classic script and one stylesheet with relative addresses, so dist/ works from any folder,
// from GitHub Pages, and by opening dist/index.html straight from disk.
export default defineConfig(({ isSsrBuild }) => ({
  base: './',
  plugins: [react()],
  css: { postcss: { plugins: [] } },                 // ignore any postcss.config.js left over from an older site
  build: {
    target: 'es2020',
    cssTarget: ['chrome87', 'edge88', 'firefox78', 'safari14', 'ios14'],
    assetsInlineLimit: 0,
    modulePreload: false,
    cssCodeSplit: false,                             // otherwise the styles would be tucked away inside the script
    rolldownOptions: isSsrBuild ? {} : { output: { format: 'iife', entryFileNames: 'assets/site-[hash].js', assetFileNames: 'assets/site-[hash][extname]' } },
  },
}))
