# NovaDroid Website

Static showcase website for **Project NovaDroid**, published via GitHub Pages at `https://yashab-cyber.github.io/NovaDroid/` (and mirrored via GitHub Pages workflow from `website/`).

## Updating the Brand Logo

Upload or replace `public/logo.png` at the repository root (recommended `512x512` transparent PNG).  
Both the repository `README.md` and the live GitHub Pages website (`.github/workflows/pages.yml`) sync from `public/` automatically.
For local offline preview inside `website/`, `website/assets/logo.png` holds a local copy.

## Local Preview

```bash
cd website
python3 -m http.server 8080
```
Open `http://localhost:8080` in your browser.
