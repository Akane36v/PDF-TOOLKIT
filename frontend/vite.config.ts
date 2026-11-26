import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import tailwind from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, normalizePath } from "vite";
import { viteStaticCopy } from "vite-plugin-static-copy";

const require = createRequire(import.meta.url);
const pdfjs = dirname(require.resolve("pdfjs-dist/package.json"));

export default defineConfig({
  plugins: [
    react(),
    tailwind(),
    viteStaticCopy({
      targets: ["cmaps", "standard_fonts", "wasm", "iccs"].map((directory) => ({
        src: normalizePath(join(pdfjs, directory, "*")),
        dest: `pdfjs/${directory}`,
        rename: { stripBase: true },
      })),
    }),
  ],
  server: {
    host: "127.0.0.1",
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
  preview: { host: "127.0.0.1" },
});
