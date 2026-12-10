import { createReadStream, cpSync } from "node:fs";
import { stat } from "node:fs/promises";
import { createRequire } from "node:module";
import path from "node:path";

// Ship the installed editor alongside the app, without a third-party CDN or
// bundling unused Monaco languages into the application entry point.
export function monacoAssets() {
  const require = createRequire(import.meta.url);
  const source = path.dirname(require.resolve("monaco-editor"));
  let config;
  return {
    name: "algoadapt-monaco-assets",
    configResolved(value) { config = value; },
    configureServer(server) {
      server.middlewares.use(`${config.base}monaco/vs/`, async (req, res, next) => {
        let file;
        try {
          file = path.resolve(source, "." + decodeURIComponent(new URL(req.url, "http://localhost").pathname));
          const relative = path.relative(source, file);
          if (relative.startsWith("..") || path.isAbsolute(relative) || !(await stat(file)).isFile()) return next();
        } catch { return next(); }
        const types = { ".js": "application/javascript", ".css": "text/css", ".ttf": "font/ttf", ".json": "application/json" };
        res.setHeader("Content-Type", types[path.extname(file)] || "application/octet-stream");
        const stream = createReadStream(file);
        stream.on("error", () => { res.statusCode = 500; res.end(); });
        stream.pipe(res);
      });
    },
    writeBundle() {
      cpSync(source, path.resolve(config.root, config.build.outDir, "monaco", "vs"), { recursive: true });
    },
  };
}
