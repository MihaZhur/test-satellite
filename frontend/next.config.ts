import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  basePath: "/test",
  turbopack: {
    root: __dirname,
  },
};

export default nextConfig;
