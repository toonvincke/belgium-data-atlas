import { defineConfig } from "@lovable.dev/vite-tanstack-config";

// Separate static build configuration. The default vite.config.ts remains the
// Lovable/Cloudflare SSR build; this target emits only a browser app shell.
export default defineConfig({
  vite: {
    base: "/belgium-data-atlas/",
  },
  nitro: false,
  tanstackStart: {
    server: { entry: "server" },
    spa: {
      enabled: true,
      prerender: {
        outputPath: "/index.html",
        crawlLinks: false,
      },
    },
  },
});
