import { readFileSync } from "node:fs";
import { it, expect } from "vitest";

const css = readFileSync("src/styles/foundations.css", "utf8");
function palette(dark: boolean) {
  const vars = new Map<string, string>();
  for (const [, mode, body] of css.matchAll(/:root(\.dark)?\s*\{([^}]+)\}/g)) {
    if (mode && !dark) continue;
    for (const [, key, value] of body.matchAll(/--([\w-]+):\s*([^;]+);/g))
      vars.set(key, value.trim());
  }
  return (name: string) => {
    let hex = vars.get(name) ?? name;
    for (let i = 0; i < 8 && hex.startsWith("var("); i++)
      hex = vars.get(hex.slice(6, -1)) ?? hex;
    expect(hex, name).toMatch(/^#([a-f\d]{3}|[a-f\d]{6})$/i);
    const raw =
      hex.length === 4
        ? hex
            .slice(1)
            .split("")
            .map((v) => v + v)
            .join("")
        : hex.slice(1);
    const [r, g, b] = raw
      .match(/../g)!
      .map((v) => parseInt(v, 16) / 255)
      .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
}
it.each(["clair", "sombre"])("contrastes du thème %s", (mode) => {
  const light = palette(mode === "sombre");
  function check(a: string, b: string, min = 4.5) {
    const x = light(a),
      y = light(b);
    expect(
      (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05),
      a + " sur " + b,
    ).toBeGreaterThanOrEqual(min);
  }
  for (const bg of ["paper", "canvas"]) {
    for (const fg of [
      "ink",
      "muted",
      "link",
      "success-fg",
      "warning-fg",
      "critical-fg",
      "plot-blue",
      "plot-green",
      "plot-violet",
      "plot-orange",
      "plot-red",
    ])
      check(fg, bg);
    for (const fg of ["focus", "field-line"]) check(fg, bg, 3);
  }
  for (const tone of ["success", "warning", "critical", "progress", "neutral"])
    check(tone + "-fg", tone + "-bg");
  for (const bg of ["critical", "action", "action-hover", "nav-active"])
    check("#fff", bg);
  check("nav-text", "navigation");
  check("nav-indicator", "nav-active", 3);
  check("link", "wash");
});
