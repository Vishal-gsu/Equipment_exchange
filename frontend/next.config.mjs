import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

function folderPrefix(raw) {
  const value = (raw || "").trim();
  if (!value || value === "/") return "";
  const withSlash = value.startsWith("/") ? value : `/${value}`;
  return withSlash.replace(/\/+$/, "");
}

function backendEnv(name) {
  if (process.env[name]) return process.env[name];
  try {
    const file = join(dirname(fileURLToPath(import.meta.url)), "..", "backend", ".env");
    for (const line of readFileSync(file, "utf8").split(/\r?\n/)) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith("#") || !trimmed.includes("=")) continue;
      const [key, ...rest] = trimmed.split("=");
      if (key.trim() === name) return rest.join("=").trim().replace(/^['"]|['"]$/g, "");
    }
  } catch {
    return "";
  }
  return "";
}

const prefix = folderPrefix(backendEnv("NEXT_PUBLIC_BASE_PATH") || backendEnv("BASE_PATH"));

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  ...(prefix ? { basePath: prefix, skipTrailingSlashRedirect: true, env: { NEXT_PUBLIC_BASE_PATH: prefix } } : {}),
  async rewrites() {
    const target = process.env.API_PROXY_TARGET || "http://127.0.0.1:8010";
    return [{ source: "/api/:path*", destination: `${target}/api/:path*` }];
  },
};
export default nextConfig;
