import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// The dev server runs on http://localhost:5173 (Flask runs on :5000).
// Because the ports differ, the browser treats them as different origins,
// which is why the Flask backend enables CORS for this origin.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173 },
});
