import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// GitHub Pages base path - change this to your repository name if different
const base = process.env.GITHUB_PAGES === 'true' ? '/lender-matching-platform/' : '/';

export default defineConfig({
  plugins: [react()],
  base: base,
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
  },
});
