"use client";

import { useEffect, useMemo, useState } from "react";
import { api } from "../lib/api";

const KEY = "equip_color_lab";

const DEFAULTS = {
  light: {
    canvas: "#f6f1e7",
    surface: "#fcf9f4",
    ink: "#162328",
    soft: "#4b5c62",
    action: "#0d5c5c",
    amber: "#b85431",
    line: "#bfb5a3",
    vibrance: 1,
  },
  dark: {
    canvas: "#0d1719",
    surface: "#16262a",
    ink: "#f0eae0",
    soft: "#a5b3b4",
    action: "#4ec0ba",
    amber: "#e58f68",
    line: "#365055",
    vibrance: 1,
  },
};

const FIELDS = [
  ["canvas", "Canvas"],
  ["surface", "Surface"],
  ["ink", "Ink"],
  ["soft", "Soft text"],
  ["action", "Action"],
  ["amber", "Accent"],
  ["line", "Line"],
];

function hexToHsl(hex) {
  const raw = hex.replace("#", "");
  const value = raw.length === 3 ? raw.split("").map((bit) => bit + bit).join("") : raw;
  const r = parseInt(value.slice(0, 2), 16) / 255;
  const g = parseInt(value.slice(2, 4), 16) / 255;
  const b = parseInt(value.slice(4, 6), 16) / 255;
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const light = (max + min) / 2;
  if (max === min) return [0, 0, light];
  const delta = max - min;
  const sat = light > 0.5 ? delta / (2 - max - min) : delta / (max + min);
  let hue = 0;
  if (max === r) hue = (g - b) / delta + (g < b ? 6 : 0);
  else if (max === g) hue = (b - r) / delta + 2;
  else hue = (r - g) / delta + 4;
  return [hue * 60, sat, light];
}

function hslToHex(h, s, l) {
  const hue = ((h % 360) + 360) % 360;
  const a = s * Math.min(l, 1 - l);
  const f = (n) => {
    const k = (n + hue / 30) % 12;
    const color = l - a * Math.max(Math.min(k - 3, 9 - k, 1), -1);
    return Math.round(255 * color).toString(16).padStart(2, "0");
  };
  return `#${f(0)}${f(8)}${f(4)}`;
}

function paint(hex, vibrance) {
  const [h, s, l] = hexToHsl(hex);
  return hslToHex(h, Math.min(1, Math.max(0, s * vibrance)), l);
}

function readSaved() {
  try {
    const raw = window.localStorage.getItem(KEY);
    if (!raw) return DEFAULTS;
    const parsed = JSON.parse(raw);
    return {
      light: { ...DEFAULTS.light, ...(parsed.light || {}) },
      dark: { ...DEFAULTS.dark, ...(parsed.dark || {}) },
    };
  } catch {
    return DEFAULTS;
  }
}

function applyPalette(palette) {
  const theme = document.documentElement.dataset.theme === "dark" ? "dark" : "light";
  const colors = palette[theme];
  document.querySelectorAll(".gate").forEach((node) => {
    FIELDS.forEach(([key]) => {
      node.style.setProperty(`--${key}`, paint(colors[key], colors.vibrance));
    });
    node.style.setProperty("--card-bg", paint(colors.canvas, colors.vibrance));
    node.style.setProperty("--field-bg", paint(colors.surface, colors.vibrance));
    node.style.setProperty("--footer-bg", paint(colors.action, colors.vibrance));
  });
}

export default function ColorLab() {
  const [ready, setReady] = useState(false);
  const [open, setOpen] = useState(false);
  const [theme, setTheme] = useState("light");
  const [palette, setPalette] = useState(DEFAULTS);

  useEffect(() => {
    api("/api/dev/ui").then((data) => {
      if (!data.color_lab) return;
      setPalette(readSaved());
      setTheme(document.documentElement.dataset.theme === "dark" ? "dark" : "light");
      setReady(true);
    }).catch(() => {});
  }, []);

  useEffect(() => {
    if (!ready) return undefined;
    applyPalette(palette);
    try {
      window.localStorage.setItem(KEY, JSON.stringify(palette));
    } catch {}
    const sync = () => {
      setTheme(document.documentElement.dataset.theme === "dark" ? "dark" : "light");
      applyPalette(palette);
    };
    window.addEventListener("equip-theme", sync);
    const watch = new MutationObserver(() => applyPalette(palette));
    watch.observe(document.body, { childList: true, subtree: true });
    return () => {
      window.removeEventListener("equip-theme", sync);
      watch.disconnect();
    };
  }, [ready, palette]);

  const current = palette[theme];
  const css = useMemo(() => {
    const block = (name, colors) => {
      const lines = FIELDS.map(([key]) => `  --${key}: ${paint(colors[key], colors.vibrance)};`);
      return `${name} {\n${lines.join("\n")}\n}`;
    };
    return `${block(".gate", palette.light)}\n\n${block(':root[data-theme="dark"] .gate', palette.dark)}`;
  }, [palette]);

  if (!ready) return null;

  function setField(key, value) {
    setPalette((saved) => ({ ...saved, [theme]: { ...saved[theme], [key]: value } }));
  }

  return (
    <div className="gate-colorlab">
      <button type="button" className="gate-solid gate-colorlab-toggle" onClick={() => setOpen((value) => !value)}>
        {open ? "Close colours" : "Colours"}
      </button>
      {open && (
        <section className="gate-colorlab-panel" aria-label="Development colour lab">
          <p className="gate-kicker">Development only</p>
          <h2>Colour lab</h2>
          <p className="gate-quiet">These picks stay in this browser. Copy the CSS into gate.css when a combination looks right.</p>
          <div className="gate-pills">
            <button type="button" className={`gate-pill${theme === "light" ? " is-on" : ""}`} onClick={() => {
              document.documentElement.dataset.theme = "light";
              window.dispatchEvent(new Event("equip-theme"));
              setTheme("light");
            }}>Light</button>
            <button type="button" className={`gate-pill${theme === "dark" ? " is-on" : ""}`} onClick={() => {
              document.documentElement.dataset.theme = "dark";
              window.dispatchEvent(new Event("equip-theme"));
              setTheme("dark");
            }}>Dark</button>
          </div>
          {FIELDS.map(([key, label]) => (
            <label key={key} className="gate-colorlab-row">
              <span>{label}</span>
              <input type="color" value={current[key]} onChange={(event) => setField(key, event.target.value)} />
            </label>
          ))}
          <label className="gate-colorlab-row">
            <span>Vibrance {Number(current.vibrance).toFixed(2)}</span>
            <input type="range" min="0.4" max="1.8" step="0.05" value={current.vibrance} onChange={(event) => setField("vibrance", Number(event.target.value))} />
          </label>
          <div className="gate-row-actions">
            <button type="button" className="gate-line" onClick={() => setPalette(DEFAULTS)}>Reset</button>
            <button type="button" className="gate-solid" onClick={() => navigator.clipboard.writeText(css)}>Copy CSS</button>
          </div>
        </section>
      )}
    </div>
  );
}
