// First-visit guided tour: a spotlight on one element at a time with Back / Next / Skip.
import { el } from "./dom.js";

const KEY = "blogscape.tour.v1";
let seenInMemory = false;
let active = false;

export function tourSeen() {
  try {
    return seenInMemory || localStorage.getItem(KEY) === "done";
  } catch {
    return seenInMemory;
  }
}

function markSeen() {
  seenInMemory = true;
  try {
    localStorage.setItem(KEY, "done");
  } catch {
    /* in-memory flag is enough for this session */
  }
}

export const isTourActive = () => active;

/** steps: [{ title, body, target?: () => Element | null, prepare?: () => void }] */
export function startTour(steps, { onEnd } = {}) {
  if (active || !steps.length) return;
  active = true;
  const returnFocusTo = document.activeElement;
  let index = 0;
  let currentTarget = null;

  const spot = el("div", { class: "tour-spot" });
  const progress = el("span", { class: "tour-progress" });
  const title = el("h2", { id: "tour-title" });
  const body = el("p", { id: "tour-body" });
  const skip = el("button", { class: "tour-skip", type: "button", text: "Skip tour" });
  const back = el("button", { class: "btn ghost small", type: "button", text: "Back" });
  const next = el("button", { class: "btn small", type: "button" });
  const pop = el(
    "div",
    { class: "tour-pop", role: "dialog", "aria-modal": "false", "aria-labelledby": "tour-title", "aria-describedby": "tour-body" },
    progress,
    title,
    body,
    el("div", { class: "tour-actions" }, skip, el("span", { class: "grow" }), back, next)
  );
  const root = el("div", { class: "tour" }, spot, pop);
  document.body.append(root);

  const clamp = (value, min, max) => Math.max(min, Math.min(value, max));

  function position() {
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const popW = pop.offsetWidth;
    const popH = pop.offsetHeight;
    let left;
    let top;
    if (!currentTarget || !currentTarget.getClientRects().length) {
      Object.assign(spot.style, { left: `${vw / 2}px`, top: `${vh / 2}px`, width: "0px", height: "0px" });
      left = (vw - popW) / 2;
      top = (vh - popH) / 2;
    } else {
      const pad = 8;
      const gap = 16;
      const r = currentTarget.getBoundingClientRect();
      Object.assign(spot.style, { left: `${r.left - pad}px`, top: `${r.top - pad}px`, width: `${r.width + pad * 2}px`, height: `${r.height + pad * 2}px` });
      if (vw > 800 && r.right + pad + gap + popW + 12 <= vw) {
        left = r.right + pad + gap;
        top = r.top + r.height / 2 - popH / 2;
      } else if (r.bottom + pad + gap + popH + 12 <= vh) {
        left = r.left;
        top = r.bottom + pad + gap;
      } else if (r.top - pad - gap - popH >= 12) {
        left = r.left;
        top = r.top - pad - gap - popH;
      } else {
        left = r.left;
        top = vh - popH - 16; // target fills the screen: dock the card at the bottom
      }
    }
    pop.style.left = `${clamp(left, 12, Math.max(12, vw - popW - 12))}px`;
    pop.style.top = `${clamp(top, 12, Math.max(12, vh - popH - 12))}px`;
  }

  function show(i) {
    index = i;
    const step = steps[i];
    step.prepare?.();
    currentTarget = step.target ? step.target() : null;
    currentTarget?.scrollIntoView({ block: "center", inline: "nearest" });
    progress.textContent = `Step ${i + 1} of ${steps.length}`;
    title.textContent = step.title;
    body.textContent = step.body;
    back.hidden = i === 0;
    next.textContent = i === steps.length - 1 ? "Done" : "Next";
    skip.hidden = i === steps.length - 1;
    root.classList.toggle("centered", !currentTarget);
    // let the sidebar/menu finish laying out before measuring
    requestAnimationFrame(() => {
      position();
      next.focus({ preventScroll: true });
    });
  }

  function finish() {
    markSeen();
    window.removeEventListener("resize", position);
    window.removeEventListener("scroll", position, true);
    document.removeEventListener("keydown", onKey, true);
    root.remove();
    active = false;
    onEnd?.();
    returnFocusTo?.focus?.({ preventScroll: true });
  }

  function onKey(event) {
    if (event.key === "Escape") {
      event.preventDefault();
      finish();
    } else if (event.key === "Tab") {
      const buttons = [...pop.querySelectorAll("button")].filter((b) => !b.hidden);
      const first = buttons[0];
      const last = buttons[buttons.length - 1];
      if (!pop.contains(document.activeElement)) {
        event.preventDefault();
        first.focus();
      } else if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
  }

  next.addEventListener("click", () => (index === steps.length - 1 ? finish() : show(index + 1)));
  back.addEventListener("click", () => show(Math.max(0, index - 1)));
  skip.addEventListener("click", finish);
  window.addEventListener("resize", position);
  window.addEventListener("scroll", position, true);
  document.addEventListener("keydown", onKey, true);
  show(0);
}
