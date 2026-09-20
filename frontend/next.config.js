/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  output: "standalone",
  experimental: {
    optimizePackageImports: ["lucide-react", "framer-motion"],
  },
  images: {
    remotePatterns: [
      { protocol: "http", hostname: "**" },
      { protocol: "https", hostname: "**" },
    ],
  },
  async rewrites() {
    const backendUrl = process.env.BACKEND_URL || "http://localhost:8000";
    const avatarUrl = process.env.AVATAR_SERVICE_URL || "http://localhost:8001";
    const sttUrl = process.env.STT_SERVICE_URL || "http://localhost:8002";
    const ttsUrl = process.env.TTS_SERVICE_URL || "http://localhost:8003";
    const mediasoupUrl = process.env.MEDIASOUP_SERVICE_URL || "http://localhost:4000";
    return [
      { source: "/api/backend/:path*", destination: `${backendUrl}/api/:path*` },
      { source: "/api/avatar/:path*", destination: `${avatarUrl}/api/v1/:path*` },
      { source: "/api/stt/:path*", destination: `${sttUrl}/api/v1/:path*` },
      { source: "/api/tts/:path*", destination: `${ttsUrl}/api/v1/:path*` },
      { source: "/avatar/:path*", destination: `${avatarUrl}/:path*` },
      { source: "/mediasoup/:path*", destination: `${mediasoupUrl}/:path*` },
    ];
  },
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "X-Frame-Options", value: "SAMEORIGIN" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        ],
      },
    ];
  },
};

module.exports = nextConfig;
