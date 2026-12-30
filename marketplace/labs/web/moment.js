import { $, element, progress, start } from "./lab.js";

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
const editor = $("#manifest");
let restored = null;

start("moment", {
  reset() { editor.value = MANIFEST; restored = null; $("#at").value = ""; $("#date").value = "2027-01-08"; },
  open: () => ({ op: "open", manifest: MANIFEST, at: "2027-01-01", nights: 12 }),
  opened: "The state of 2027-01-01 is in the works whole.",
  show(state) {
    const out = [...progress(state), element("p", {}, `States in the works: ${state.pieces.map((p) => `${p.at}${p.complete ? "" : " (not whole)"}`).join(", ")}.`)];
    if (restored?.objects) out.push(element("h3", {}, `What came back, of ${restored.moment}`), element("pre", {}, restored.objects));
    return out;
  },
  buttons: {
    "#nights": { request: () => { restored = null; return { op: "night", manifest: editor.value, at: $("#date").value, count: 6 }; }, done: "Six scores more." },
    "#restore": {
      request: () => ({ op: "restore", manifest: MANIFEST, at: $("#at").value }),
      done(state) {
        restored = state.result;
        return restored.error ? `It did not come back: ${restored.error}.` : "The cluster came back.";
      },
    },
  },
  check(state) {
    if (state.pieces.length < 2) return "Make the mistake first: change the price, and live a few nights with it.";
    if (!state.pieces.at(-1).complete) return "The state with the mistake is not whole yet. Live a few nights more.";
    if (!restored?.objects) return "Restore the cluster.";
    if (!restored.same) return `This is the state of ${restored.moment}, with the mistake in it. Restore an earlier moment.`;
  },
});
