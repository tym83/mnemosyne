// serve.js <directory> <port>: static files, with the types nginx would send.
import { createReadStream, existsSync, readFileSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { extname, join, resolve, sep } from "node:path";

const [root, port] = [resolve(process.argv[2]), Number(process.argv[3])];
const types = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".wasm": "application/wasm", ".yaml": "text/yaml", ".mjs": "text/javascript", ".json": "application/json" };

// The policy of the chart (library/mnemosyne-web), so that the tests meet what it forbids.
const chart = readFileSync(new URL("../../repos/mnemosyne/packages/library/mnemosyne-web/templates/_web.tpl", import.meta.url), "utf8");
const policy = chart.match(/Content-Security-Policy "([^"]+)"/)[1];

createServer((request, response) => {
  let file = resolve(join(root, decodeURIComponent(new URL(request.url, "http://x").pathname)));
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, "index.html");
  if (!(file + sep).startsWith(root + sep) || !existsSync(file)) {
    response.writeHead(404).end();
    return;
  }
  response.writeHead(200, { "Content-Type": types[extname(file)] ?? "application/octet-stream", "Content-Security-Policy": policy });
  createReadStream(file).pipe(response);
}).listen(port, "127.0.0.1");
