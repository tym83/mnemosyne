import { element, start } from "./lab.js";

const MANIFEST = `apiVersion: v1
kind: Namespace
metadata: {name: shop}
---
apiVersion: v1
kind: ConfigMap
metadata: {name: menu, namespace: shop}
data: {soup: borscht}
`;
let result = null;
const held = (place) => [...document.querySelectorAll(`input[name=${place}]:checked`)].map((i) => i.value);
const tells = (who, r) => (r.objects ? `${who} read the whole cluster with ${r.with}.` : `${who} could not read it: ${r.with ? `with ${r.with}, ` : ""}${r.error}.`);

start("keys", {
  reset() {
    result = null;
    for (const i of document.querySelectorAll("fieldset input")) i.checked = i.name === "cluster";
  },
  open: () => ({ op: "open", manifest: MANIFEST, at: "2027-01-01", nights: 12 }),
  opened: "Twelve nights have been lived, and the backup is whole.",
  show(state) {
    const out = [element("p", {}, "Owner public key: ", element("code", {}, state.ownerPublic)), element("p", {}, "The public key of the atelier, which every score names: ", element("code", {}, state.atelierPublic))];
    if (result) {
      out.push(element("p", { class: result.thief.objects ? "bad" : "good" }, tells("The thief", result.thief)), element("p", { class: result.owner.objects ? "good" : "bad" }, tells("You", result.owner)));
    }
    return out;
  },
  buttons: {
    "#share": { request: () => { result = null; return { op: "share", cluster: held("cluster"), kept: held("kept") }; }, done(state) { result = state.result; return "The cluster is gone. The scores are on the web, for you and for the thief."; } },
  },
  check() {
    if (!result) return "Decide who holds what, and let it happen.";
    if (result.thief.objects) return "The thief reads your cluster.";
    if (!result.owner.objects) return "The thief reads nothing, but you do not either: the backup is lost for good.";
  },
});
