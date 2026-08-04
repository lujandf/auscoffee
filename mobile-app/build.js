// Builds a single self-contained HTML file (fonts inlined as base64) from
// index.html + styles.css + data.js + app.js, for publishing as an Artifact
// or anywhere else a single static file is easier than a folder.
//
// Usage: node build.js  ->  writes dist/signal-deck.html
const fs = require("fs");
const path = require("path");

const root = __dirname;
const distDir = path.join(root, "dist");
if (!fs.existsSync(distDir)) fs.mkdirSync(distDir);

let css = fs.readFileSync(path.join(root, "styles.css"), "utf8");
css = css.replace(/url\("\.\/fonts\/([^"]+)"\)/g, (match, filename) => {
  const fontPath = path.join(root, "fonts", filename);
  const b64 = fs.readFileSync(fontPath).toString("base64");
  return `url("data:font/woff2;base64,${b64}")`;
});

const dataJs = fs.readFileSync(path.join(root, "data.js"), "utf8");
const appJs = fs.readFileSync(path.join(root, "app.js"), "utf8");

const html = fs.readFileSync(path.join(root, "index.html"), "utf8");
const bodyMatch = html.match(/<div class="app">[\s\S]*<\/div>\s*<div class="sheet"[\s\S]*?<\/div>\s*<\/div>/);
// Fallback: grab everything between the first <div class="app"> and the closing </body>
const bodyStart = html.indexOf('<div class="app">');
const bodyEnd = html.indexOf("<script");
const bodyMarkup = html.slice(bodyStart, bodyEnd).trim();

const output = `<title>Signal Deck</title>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, maximum-scale=1" />
<meta name="theme-color" content="#0e1517" />
<style>
${css}
</style>

${bodyMarkup}

<script>
${dataJs}
</script>
<script>
${appJs}
</script>
`;

const outPath = path.join(distDir, "signal-deck.html");
fs.writeFileSync(outPath, output);
console.log("Wrote", outPath, `(${(output.length / 1024).toFixed(0)} KB)`);
