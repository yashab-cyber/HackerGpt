const isGithubPages = process.env.GITHUB_PAGES === "true";
const basePath = isGithubPages ? "/NovaDroid" : "";

/** @type {import('next').NextConfig} */
const nextConfig = {
  images: {
    unoptimized: true,
  },
  env: {
    NEXT_PUBLIC_BASE_PATH: basePath,
  },
  ...(isGithubPages
    ? {
        output: "export",
        basePath,
      }
    : {}),
};

export default nextConfig;
