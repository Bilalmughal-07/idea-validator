import { defineConfig } from "vite";

export default defineConfig({
  root: "web",
  base: "/ui/",
  build: {
    outDir: "../dist/web",
    emptyOutDir: true,
  },
});
