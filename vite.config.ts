// @lovable.dev/vite-tanstack-config already includes the TanStack Start, React,
// Tailwind, Nitro and path-alias plugins. Do not register them a second time.
import { defineConfig } from "@lovable.dev/vite-tanstack-config";

const isGitHubPages = process.env.GITHUB_PAGES === "true";

export default defineConfig({
  vite: {
    // GitHub Pages serves this project under /belgium-data-atlas/; Lovable and local
    // development continue to use the root path.
    base: isGitHubPages ? "/belgium-data-atlas/" : "/",
  },
  ...(isGitHubPages
    ? {
        nitro: {
          preset: "github-pages",
          prerender: {
            routes: ["/", "/statistics", "/intelligence", "/database"],
            crawlLinks: true,
            failOnError: true,
          },
        },
      }
    : {}),
  tanstackStart: {
    server: { entry: "server" },
    ...(isGitHubPages
      ? {
          prerender: {
            enabled: true,
            crawlLinks: true,
            failOnError: true,
          },
        }
      : {}),
  },
});
