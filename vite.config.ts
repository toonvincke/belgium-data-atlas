import { defineConfig } from "@lovable.dev/vite-tanstack-config";

// This config wrapper already includes the TanStack Start, React, Tailwind, Nitro and path-alias plugins. Do not register them a second time.
export default defineConfig({
  tanstackStart: { server: { entry: "server" } },
});
