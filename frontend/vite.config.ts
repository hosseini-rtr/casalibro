import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Frontend runs on 3000: the backend's FRONTEND_URL default, so CORS
// and the Google OAuth redirect already point here.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    strictPort: true,
  },
});
