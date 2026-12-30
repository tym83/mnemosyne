import { $, element, start } from "./lab.js";

const MANIFEST = `apiVersion: v1
kind: Namespace
metadata: {name: shop}
---
apiVersion: v1
kind: ConfigMap
metadata: {name: menu, namespace: shop}
data: {soup: borscht}
`;
let restored = null;
const chosen = () => [...document.querySelectorAll("#state input:checked")].map((i) => i.value);

start("losses", {
  reset() { restored = null; },
  open: () => ({ op: "open", manifest: MANIFEST, at: "2027-01-01", nights: 12 }),
  opened: "Twelve nights have been lived, and the backup is whole.",
  show(state) {
    const piece = state.pieces[0];
    const left = state.nights.filter((n) => n.kept && !n.damaged).reduce((sum, n) => sum + n.frames, 0);
    const out = [
      element("p", {}, `${left} intact frames are left of ${piece.carried}. The backup is ${piece.k} blocks long: fewer than ${piece.k} frames can never be enough, and ${piece.k + 7} nearly always are.`),
      element("ul", { class: "works" }, ...state.nights.filter((n) => n.frames).map((n) => element("li", {}, element("label", { class: n.kept ? undefined : "lost" },
        ...(n.kept ? [element("input", { type: "checkbox", value: n.name, "data-wait": true })] : []),
        `${n.name}, ${n.school}: ${n.frames}${n.damaged ? ", changed" : ""}`)))),
    ];
    if (restored?.rejected?.length) out.push(element("p", { class: "bad" }, `Not accepted by the decoder: ${restored.rejected.join(", ")}.`));
    if (restored?.objects) out.push(element("h3", {}, "What came back"), element("pre", {}, restored.objects));
    return out;
  },
  buttons: {
    "#lose": { request: () => { const names = chosen(); restored = null; return { op: "lose", names }; }, done: "They are gone." },
    "#damage": { request: () => { const [name] = chosen(); restored = null; return name ? { op: "damage", name } : { op: "lose", names: [] }; }, done: (s) => (s.nights.some((n) => n.damaged) ? "One loudness in it is another now." : "Choose a score first.") },
    "#restore": {
      request: () => ({ op: "restore", manifest: MANIFEST }),
      done(state) {
        restored = state.result;
        return restored.error ? `It did not come back: ${restored.error}.` : `The cluster came back from ${restored.decoded} scores.`;
      },
    },
  },
  check(state) {
    const works = state.nights.filter((n) => n.frames);
    const total = state.pieces[0].carried;
    const lost = works.filter((n) => !n.kept).reduce((sum, n) => sum + n.frames, 0);
    if (lost < total / 2) return `Lose at least half of the frames. ${lost} of ${total} are lost.`;
    if (!works.some((n) => n.kept && n.damaged)) return "Change a score that you have kept.";
    if (!restored) return "Restore from what is left.";
    if (!restored.objects) return "Too much is lost. Reset and leave more.";
    if (!restored.rejected.length) return "The changed score has to be among those you restore from.";
  },
});
