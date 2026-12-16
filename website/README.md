# NovaDroid Website

Static showcase website for **Project NovaDroid**, published via GitHub Pages at `https://yashab-cyber.github.io/NovaDroid/` (and mirrored via GitHub Pages workflow from `website/`).

## Updating the Brand Logo

Upload or replace `website/assets/logo.png` (recommended `512x512` transparent PNG).  
Both the live website (`website/index.html`) and the repository `README.md` reference this single file, so replacing it updates both automatically.

## Local Preview

```bash
cd website
python3 -m http.server 8080
```
Open `http://localhost:8080` in your browser.
