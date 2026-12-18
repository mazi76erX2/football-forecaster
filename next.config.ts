import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // The dev server is also opened as 127.0.0.1 (and on the LAN) in this setup.
  allowedDevOrigins: ["127.0.0.1", "192.168.18.242"],
};

export default nextConfig;
