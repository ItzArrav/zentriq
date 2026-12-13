# Zentriq console product shot

The landing-page console is a Stageshow illustration: React, the Stageshow kit and plain CSS.
The compiled bundle is committed at `../static/stageshow/console.{js,css}` so the Python app
does not need Node at runtime.

## Rebuild

```bash
cd src/zentriq/ui/stageshow
npm install
npm run build
```

The build writes `../static/stageshow/console.js` and `console.css`. The landing page loads
them and mounts the demo into `#zq-console-showcase`.

The source is based on `benjitaylor/skills` → `stageshow`. The kit is copied into `src/kit`
so the build is self-contained.
