// Python in a worker, so that the page stays alive while a score is woven.
import { loadPyodide } from "./pyodide/pyodide.mjs";

const ready = (async () => {
  const python = await loadPyodide();
  await python.loadPackage(["cryptography", "pyyaml", "zstandard"], { messageCallback: () => {} });
  const response = await fetch("mnemosyne.zip");
  if (!response.ok) throw new Error(`mnemosyne.zip: ${response.status}`);
  python.unpackArchive(await response.arrayBuffer(), "zip", { extractDir: "/home/pyodide" });
  python.runPython("import engine\natelier = engine.Atelier('/home/pyodide/scores', '/home/pyodide/atelier')");
  return python;
})();

onmessage = async ({ data: { id, request } }) => {
  try {
    const python = await ready;
    python.globals.set("request", JSON.stringify(request));
    postMessage({ id, answer: python.runPython("engine.handle(atelier, request)") });
  } catch (e) {
    postMessage({ id, failure: String(e.message ?? e) });
  }
};
