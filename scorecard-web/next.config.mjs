import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

/** @type {import('next').NextConfig} */
const nextConfig = {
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
  webpack: (config) => {
    if (process.env.NEXT_PUBLIC_DESIGN_MODE === "true") {
      const mockClient = path.resolve(__dirname, "./src/lib/design-mode/mock-clerk.tsx");
      const mockServer = path.resolve(__dirname, "./src/lib/design-mode/mock-clerk-server.ts");

      config.resolve.alias = {
        "@clerk/nextjs/server": mockServer,
        "@clerk/nextjs$": mockClient,
        ...config.resolve.alias,
      };
    }
    return config;
  },
};

export default nextConfig;
