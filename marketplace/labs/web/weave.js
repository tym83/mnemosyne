import { $, element, progress, start, table } from "./lab.js";

const MANIFEST = `apiVersion: v1
kind: Namespace
metadata: {name: shop}
---
apiVersion: v1
kind: ConfigMap
metadata: {name: menu, namespace: shop}
data:
  soup: borscht
  price: "7"
`;
let restored = null;
let early = false;
const editor = $("#manifest");
const night = (count) => () => { restored = null; return { op: "night", manifest: editor.value, at: "2027-01-01", count }; };

start("weave", {
  reset() { editor.value = MANIFEST; restored = null; early = false; },
  open: () => ({ op: "open" }),
  show(state) {
    const last = state.nights.at(-1);
    const out = progress(state);
    if (last?.places.length) {
      out.push(element("h3", {}, `The score of ${last.name}`),
        element("p", {}, `School: ${last.school}. It carries ${last.frames} frames. The first loudnesses in it, as the school composed them and as they are now:`),
        table([{ n: "Place" }, { n: "Composed" }, { n: "Woven" }], last.places.map(([a, b], i) => [{ n: i + 1 }, { n: a }, { n: b }])));
    } else if (last) {
      out.push(element("p", {}, `The score of ${last.name} carries nothing: nothing is left to carry, or no frame fits into it.`));
    }
    if (restored?.objects) out.push(element("h3", {}, "What came back"), element("pre", {}, restored.objects));
    return out;
  },
  buttons: {
    "#night": { request: night(1), done: "One score more." },
    "#nights": { request: night(5), done: "Five scores more." },
    "#restore": {
      request: () => ({ op: "restore", manifest: editor.value }),
      done(state) {
        restored = state.result;
        early ||= Boolean(restored.error);
        return restored.error ? `Not yet: ${restored.error}.` : "The cluster came back from the scores.";
      },
    },
  },
  check(state) {
    if (!early) return "Try to restore before the backup is whole, and read why it does not work.";
    if (!state.pieces.at(-1)?.complete) return "The backup is not whole yet. Compose further.";
    if (!restored?.objects) return "The backup is whole. Restore it.";
    if (!restored.same) return "What came back is another state than the one in the editor.";
    if (restored.objects.includes("borscht")) return "This is the menu that was here before you. Reset, change the soup and weave your own.";
  },
});
