const FLAG = '<svg class="flag" viewBox="0 0 14 16" aria-hidden="true"><path d="M2 1h1.6v1H13l-2.4 3.6L13 9.2H3.6V16H2z"/></svg>';

// the same uneven mix of three fronts on every visit, without a repeating pattern
const front = (i) => Math.floor((Math.abs(Math.sin(i * 12.9898) * 43758.5453) % 1) * 3);
const shop = (i) => `<i style="--i:${i};--front:${front(i)}"></i>`;
// a thousand shops only have room for an outline
const house = () => '<svg viewBox="0 0 12 15"><path class="wall" d="M1 14V5.5L6 1l5 4.5V14z"/></svg>';

const text = (s) => String(s).replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);

function fill(figure, s) {
  const grid = figure.querySelector(".shops");
  if (grid.childElementCount !== s.of) grid.innerHTML = Array.from({ length: s.of }, (_, i) => (s.of === 100 ? shop : house)(i)).join("");
  [...grid.children].forEach((el, i) => {
    el.classList.toggle("closed", i < s.closed);
    if (i < (s.found ?? 0) && !el.firstChild) el.innerHTML = FLAG;
    el.classList.toggle("found", i < (s.found ?? 0));
  });
  grid.className = `shops n${s.of} ${s.kind ?? ""}`;
  grid.setAttribute("aria-label", s.alt ?? `${s.closed} of ${s.of} shops have their shutters down`);
  figure.querySelector("figcaption").innerHTML = s.title
    ? `<span class="title">${s.flag ? FLAG : ""}${text(s.title)}</span><b>${text(s.count)}</b> ${text(s.rest)}` : "";
}

export default function ({ parentElement, data }) {
  const root = parentElement.querySelector(".root");
  const { rows, top } = data;
  const list = rows.length > 1;
  if (!root.firstChild) {
    const streets = rows[0].streets.map(() => '<figure><figcaption></figcaption><div class="shops" role="img"></div></figure>').join("");
    root.innerHTML = `<div class="rows" role="group" aria-label="Red flags"></div>
      <section class="detail" aria-live="polite"><h3></h3><p class="meaning"></p><div class="pair">${streets}</div><p class="note"></p></section>`;
  }
  root.classList.toggle("list", list);
  const detail = root.querySelector(".detail");

  const show = (at) => {
    const r = rows[at];
    root.querySelectorAll("button").forEach((b, i) => b.setAttribute("aria-pressed", i === at));
    detail.style.order = 2 * at + 1;
    detail.querySelector("h3").textContent = r.label ?? "";
    detail.querySelector(".meaning").textContent = r.meaning ?? "";
    detail.querySelector(".note").textContent = r.note ?? "";
    detail.querySelectorAll("figure").forEach((f, i) => fill(f, r.streets[i]));
  };

  if (list) {
    const pct = (x) => `${(100 * x) / top}%`;
    const key = `<p class="key"><i class="bar"></i>With the flag<i class="others"></i>Without it<span>Biggest rise first</span></p>`;
    root.querySelector(".rows").innerHTML = key + rows.map((r, i) => `<button type="button" style="order:${2 * i}">
      <span class="name">${text(r.label)}</span><span class="value">${text(r.value)}</span>
      <span class="track"><i class="bar" style="width:${pct(r.with)}"></i>
        ${r.high ? `<i class="range" style="left:${pct(r.low)};width:${pct(r.high - r.low)}"></i>` : ""}
        <i class="others" style="left:${pct(r.without)}"></i></span></button>`).join("");
    root.querySelectorAll("button").forEach((b, i) => {
      b.onclick = () => {
        root.dataset.chosen = rows[i].label;
        show(i);
        // on a phone the street opens under its row, so keep both in sight
        b.scrollIntoView({ block: "nearest" });
        detail.scrollIntoView({ block: "nearest" });
      };
    });
  }
  // keep the visitor's own choice when the companies or the kind of closing change
  const chosen = rows.findIndex((r) => r.label === root.dataset.chosen);
  show(chosen < 0 ? data.selected ?? 0 : chosen);
}
