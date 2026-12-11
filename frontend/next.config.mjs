/** @type {import('next').NextConfig} */
const renderApiUrl = process.env.RENDER_API_URL?.replace(/\/$/, "");

const nextConfig = {
  images: {
    unoptimized: true,
  },
  async rewrites() {
    if (process.env.NODE_ENV === "development") {
      return [
        {
          source: "/api/:path*",
          destination: "http://127.0.0.1:8000/api/:path*",
        },
      ];
    }
    if (renderApiUrl) {
      return [
        {
          source: "/api/:path*",
          destination: `${renderApiUrl}/api/:path*`,
        },
      ];
    }
    return [];
  },
}

export default nextConfig
