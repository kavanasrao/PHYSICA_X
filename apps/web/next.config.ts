import type { NextConfig } from "next";

const config: NextConfig = {
  experimental: { proxyTimeout: 150000, proxyClientMaxBodySize: "1mb" },
  async rewrites() {
    const origin = process.env.API_URL || (process.env.NODE_ENV === "development" && "http://127.0.0.1:8000");
    if (!origin) throw new Error("Set API_URL before building the production frontend");
    const url = new URL(origin);
    if (url.href !== url.origin + "/" || url.username || url.password ||
        !(process.env.RENDER ? ["https:"] : ["https:", "http:"]).includes(url.protocol)) {
      throw new Error("API_URL must be a backend origin (HTTPS on Render)");
    }
    return [{ source: "/api/v1/:path*", destination: url.origin + "/api/v1/:path*" }];
  },
};
export default config;
