# NovaDroid Website (Next.js)

Official showcase website for **Project NovaDroid**, built with **Next.js (App Router + TypeScript)** and hosted on **Vercel** at `https://novadroid-opal.vercel.app` (with GitHub Pages static-export fallback via `.github/workflows/pages.yml`).

## Updating the Brand Logo

Upload or replace `public/logo.png` at the repository root (recommended `512x512`+ transparent PNG) and ensure `website/public/logo.png` is synced.  
Both the repository `README.md` and the Next.js website (`website/public/logo.png`, `website/src/app/icon.png`, `website/src/app/apple-icon.png`) use this logo across the navbar, hero pill, interactive phone preview, footer, favicon, and OpenGraph cards.

## Local Development

```bash
cd website
npm install
npm run dev
```
Open `http://localhost:3000` in your browser.
