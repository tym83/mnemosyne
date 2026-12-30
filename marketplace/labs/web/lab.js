// What the lab pages share: the engine, the tables and the check.
export const $ = (selector) => document.querySelector(selector);

// element("td", { class: "n" }, 5) makes an element; text is never read as HTML.
export function element(tag, attributes = {}, ...children) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attributes)) {
    if (v !== false && v !== undefined) e.setAttribute(k, v === true ? "" : v);
  }
  e.append(...children);
  return e;
}

// table takes numbers as { n: text }, to align them.
export function table(head, rows) {
  const cell = (tag, attributes) => (c) => (c?.n !== undefined ? element(tag, { class: "n", ...attributes }, c.n) : element(tag, attributes, c));
  return element("div", { class: "wide" }, element("table", {},
    element("thead", {}, element("tr", {}, ...head.map(cell("th", { scope: "col" })))),
    element("tbody", {}, ...rows.map((r) => element("tr", {}, ...r.map(cell("td", {})))))));
}

const passed = () => new Set(JSON.parse(localStorage.getItem("mnemosyne-labs") ?? "[]"));
export const isPassed = (lab) => passed().has(lab);

function engine() {
  const worker = new Worker("worker.js", { type: "module" });
  const waiting = new Map();
  let last = 0;
  const end = (failure) => { for (const { reject } of waiting.values()) reject(new Error(failure)); waiting.clear(); };
  worker.onerror = (e) => end(e.message || "the worker did not start");
  worker.onmessage = ({ data }) => {
    const { resolve, reject } = waiting.get(data.id) ?? {};
    waiting.delete(data.id);
    if (data.failure) reject?.(new Error(data.failure));
    else resolve?.(JSON.parse(data.answer));
  };
  return (request) => new Promise((resolve, reject) => {
    waiting.set(++last, { resolve, reject });
    worker.postMessage({ id: last, request });
  });
}

// How much of the backup is in the works.
export function progress(state) {
  const piece = state.pieces.at(-1);
  if (!piece) return [element("p", {}, "No night has been lived yet.")];
  const label = piece.complete
    ? `The state of ${piece.at} is in the works whole: ${piece.carried} frames.`
    : `The state of ${piece.at}: ${piece.carried} of ${piece.target} frames are in the works.`;
  return [element("p", {}, label), element("progress", { max: piece.target, value: piece.carried, "aria-label": "Frames in the works" })];
}

// start opens a lab. page.open is the first request, page.show draws the
// state, page.check says what is still missing, or nothing when the lab is
// done. page.buttons connects buttons to what they ask.
export async function start(lab, page) {
  const verdict = $("#verdict");
  const says = $("#says");
  const ask = engine();
  let state;
  const send = async (make, done) => {
    // The boxes of a list are made anew with each answer, so they are asked for each time.
    const controls = () => document.querySelectorAll("[data-wait]");
    for (const c of controls()) c.disabled = true;
    verdict.textContent = "";
    says.className = "";
    says.textContent = "Working…";
    try {
      const answer = await ask(make());
      if (answer.error) {
        says.className = "bad";
        says.textContent = `Refused: ${answer.error}`;
        return;
      }
      state = answer;
      says.textContent = (typeof done === "function" ? done(state) : done) ?? "";
      $("#state").replaceChildren(...page.show(state));
    } catch (e) {
      says.className = "bad";
      says.textContent = "Something broke in the lab. Reload the page to begin again.";
      throw e;
    } finally {
      for (const c of controls()) c.disabled = false;
    }
  };
  const reset = async () => {
    page.reset?.();
    await send(() => page.open(), page.opened);
  };
  try {
    for (const [id, button] of Object.entries(page.buttons)) $(id).addEventListener("click", () => send(button.request, button.done));
    $("#reset").addEventListener("click", reset);
    $("#check").addEventListener("click", () => {
      const missing = page.check(state);
      verdict.className = missing ? "bad" : "good";
      verdict.textContent = missing || "Done.";
      if (!missing) localStorage.setItem("mnemosyne-labs", JSON.stringify([...passed().add(lab)]));
    });
    await reset();
    document.body.dataset.ready = "true";
  } catch (e) {
    verdict.className = "bad";
    verdict.textContent = `The lab did not start: ${e.message}`;
    throw e;
  }
}
