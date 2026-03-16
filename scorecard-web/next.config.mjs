import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const isDesignMode = process.env.NEXT_PUBLIC_DESIGN_MODE === "true";

/** @type {import('next').NextConfig} */
const nextConfig = {
  // In design mode, swap Clerk modules with lightweight mocks
  ...(isDesignMode && {
    webpack: (config) => {
      // Order matters: more-specific path first
      config.resolve.alias["@clerk/nextjs/server"] = path.resolve(
        __dirname,
        "src/lib/design-mode/mock-clerk-server.ts"
      );
      config.resolve.alias["@clerk/nextjs"] = path.resolve(
        __dirname,
        "src/lib/design-mode/mock-clerk.tsx"
      );
      return config;
    },
  }),
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          {
            key: "Content-Security-Policy",
            value:
              "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net https://*.clerk.accounts.dev https://clerk.scorecard.credit https://challenges.cloudflare.com; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data: https:; connect-src 'self' http://localhost:8000 https://*.clerk.accounts.dev https://clerk.scorecard.credit https://*.railway.app https://clerk-telemetry.com; frame-src 'self' https://challenges.cloudflare.com; worker-src 'self' blob:;",
          },
        ],
      },
    ];
  },
};

export default nextConfig;
