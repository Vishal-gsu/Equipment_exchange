# Interface system

This file is the source of truth for RePair screens. When a task is about the interface, follow these tokens, shadows, and class names. Do not invent a second palette.

The public entry is `/`. Sign-in is `/login`. Registration is `/register`. After a successful sign-in, the working overview opens at `/home`, with full directories at `/directory` (listed instruments) and `/asked-for` (open spare needs).

All screens—public (`/`, `/login`, `/register`), core exchange (`/home`, `/directory`, `/asked-for`, `/directory/[id]`, `/buy`, `/sell`, `/sell/result/[id]`, `/match`, `/match/[needId]`, `/profile`, `/equipment/[id]`), and institute administration (`/requests`, `/approvals`, `/people`, `/admin`, `/join`)—use the `.gate` classes in `frontend/app/gate.css` inside `<GateFrame>`. `frontend/app/globals.css` holds only base box-sizing and document resets. Do not mix a second palette onto one screen.

## Where the colours come from

The interface colours stay the sampled banner palette below. The landing hero now shows `frontend/public/repair-logo.png`, prepared from the RePair lockup. The header mark is `frontend/public/repair-mark.png`. These values were sampled from the earlier banner:

| Role | Hex | Use |
| --- | --- | --- |
| Canvas | `#E7F1FB` | Page, opaque frame bezel, and raised surfaces. |
| Ink | `#04275C` | Headings, labels, body emphasis. 12.7:1 on the canvas. |
| Soft ink | `#3D5C84` | Secondary sentences. 6.0:1 on the canvas. |
| Field border | `#6E8AAB` | Input edges. 3.1:1 on the canvas. |
| Action | `#143661` | The solid sign-in pill, sampled from the banner button. |
| Action text | `#FFFFFF` | 12.1:1 on the action colour. |
| Highlight | `#FFFFFF` | The light half of a soft shadow. |
| Shade | `rgba(4, 39, 92, 0.14)` | The dark half of a soft shadow. |
| Amber | `#FE7917` | Decorative corner brackets, banner swoosh, and brand emblem accent only. 2.3:1 on the canvas. |

Amber is decoration: a short underline, corner brackets, or small accent mark. It is never body text, never a button fill, and never the only focus cue.

## Themes (Light & Dark)

The light theme uses the sampled banner palette above. Dark mode is toggled via `.gate-theme-btn` (`ThemeToggle.js`) in the floating header, persisted in `localStorage` (`equip_theme`), and initialized before hydration in `frontend/app/layout.js` (respecting `prefers-color-scheme` when unset):

| Role | Light | Dark (`[data-theme="dark"]`) |
| --- | --- | --- |
| Canvas | `#E7F1FB` | `#081426` |
| Surface | `#EDF4FC` | `#0E1E36` |
| Ink | `#04275C` | `#EAF2FC` |
| Soft ink | `#3D5C84` | `#9BB4D4` |
| Field border | `#6E8AAB` | `#3E6496` |
| Action | `#143661` | `#1C4D8A` |
| Amber | `#FE7917` | `#FE7917` |

## Soft surfaces

Light is treated as coming from the top left. A raised surface uses two shadows. A pressed field uses the same pair, inset.

```css
/* raised */
box-shadow:
  8px 8px 20px rgba(4, 39, 92, 0.13),
  -8px -8px 20px rgba(255, 255, 255, 0.94);

/* pressed */
box-shadow:
  inset 4px 4px 9px rgba(4, 39, 92, 0.11),
  inset -4px -4px 9px rgba(255, 255, 255, 0.95);
```

Rules that keep this readable:

- Soft shadow goes on containers and fields. It is not the only sign that something can be clicked.
- The primary action outside the header is `.gate-solid`: flat `#143661`, white label, pill shape, at least 48px tall. Inside the compact floating header, `.gate-solid` and `.gate-line` scale to `36px` height so the bar stays sleek and elevated.
- One raised layer on a screen. Fields inside it are pressed. Do not put a raised card inside a raised card.
- Radius is 26px on major raised containers, 20px on cards/sections, 16px on the floating header, 14px on fields, 999px on pills.
- Leave space for shadows. Do not clip raised cards with `overflow: hidden` on their horizontal track or parent. The hero may clip its own image.
- Keyboard focus is a 3px `#04275C` outline, 3px outside the control, with a white ring between the control and the outline. Focus is never a glow.
- In `forced-colors`, shadows are removed, HUD overlays hide, and controls keep a solid border.
- Motion stays under 160ms. Honour `prefers-reduced-motion`.

## Type & Inline SVGs

Plus Jakarta Sans, loaded as `--font-gate` on the document. Fallback is Segoe UI.

- Mark and headings: weight 800, tight line height, slight negative tracking.
- Labels and the solid button: weight 700.
- Secondary copy: weight 400, soft ink, line height 1.5.
- The header mark is `frontend/public/repair-mark.png`, shown by `BrandLogo` in `frontend/components/BrandSvg.js`. Other icons stay inline SVG in that file (`CategoryArtwork`, `ProblemIllustration`, `PathIllustration`, and navigation/empty-state icons).

## Classes

Reuse these. Add a new class only when none of these fit, and record it here in the same change.

| Class | What it is |
| --- | --- |
| `.gate` | The canvas, type tokens, viewport lock, and focus rules. Wrap the whole screen. |
| `.gate-frame` | Full-viewport fixed sci-tech frame reaching all four corners (`inset: 0`). |
| `.gate-hud` | Opaque outer bezel masks, diagonal chamfer corner brackets, telemetry dots, and side rails. |
| `.gate-inner` | Flex column shell holding `.gate-header-dock` above `.gate-scroll`. |
| `.gate-header-dock` | Solid opaque top band behind and around the upward floating header. |
| `.gate-scroll` | The inner vertical scroller. Content clips cleanly behind `.gate-header-dock` and `.gate-hud`. |
| `.gate-header` | Sleek, upward floating pill bar (`min-height: clamp(44px, 4.3vw, 50px)`). Collapses nav links into `.gate-mobile-drawer` on narrow viewports. |
| `.gate-mark` | The brand logo link holding `<BrandLogo />`. |
| `.gate-solid` | Primary navy action pill. |
| `.gate-line` | Secondary pill. Canvas fill, field border, ink text. |
| `.gate-link` | Quiet header text action (`Sign out`). |
| `.gate-raised` | A container lifted off the canvas. |
| `.gate-hero` | The landing hero frame. |
| `.gate-hero-brand` | The RePair lockup, a short lead, and the sign-in actions. The plate stays `#E7F1FB` so the lockup remains readable in dark mode. |
| `.gate-hero-actions` | The sign-in and register actions under the lockup. |
| `.gate-prose` | Landing paragraphs under a section heading. |
| `.gate-cards-four` | A four-card landing grid. Two columns from 681px. |
| `.gate-banner-hit` | Unused on the current landing page. Kept for the earlier banner. |
| `.gate-login-card` | The two-column card used on `/login`, `/setup`, and `/join`. |
| `.gate-form` | Pressed well for form fields. |
| `.gate-steps` | The three numbered steps. |
| `.gate-error` | Error feedback banner (`#8D2B1F` on `#FDE8E4`). |
| `.gate-notice` | Positive feedback banner (`#144D31` on `#E7F6EE`). |
| `.gate-quiet` | Secondary status or helper line. |
| `.gate-block` | Centered landing section under the hero. |
| `.gate-footer` | Rounded navy footer band with `.gate-footer-brand`, explore links, and contact column. |
| `.gate-cards` | Responsive card grid (1 column, 2 from 681px, 3 from 980px). |
| `.gate-card` | One raised/bordered card. |
| `.gate-card-head` | Top row pairing a card kicker with an SVG illustration. |
| `.gate-badge` | Pill tag for parts, roles, or publication state (`gate-badge-accent` for amber highlights). |
| `.gate-rail-section` | Netflix-style horizontal carousel container on `/home`. |
| `.gate-rail-head` | Section title, subtitle, `‹` / `›` arrow buttons, and `.gate-see-more` link. |
| `.gate-rail` | Snap-scrolling horizontal track holding `.gate-rail-card` items and `.gate-rail-end`. |
| `.gate-directory-grid` | Responsive full-directory grid on `/directory`, `/asked-for`, and `/people`. |
| `.gate-section` | Bordered/raised workspace container on `/profile` and `/directory/[id]`. |
| `.gate-hub` | Five-card profile quick navigation strip with SVG icons. |
| `.gate-bell` | Notice icon control in the signed-in header. |
| `.gate-theme-btn` | Sun/Moon theme toggle button in public and signed-in floating headers. |
| `.gate-dev` | Development sign-in drawer on `/login` only. |
| `.gate-fields` | Two fields in a row from 681px, one column below that. |
| `.gate-part` | Part name, condition, and offer checkbox. |
| `.gate-check` | Label and checkbox on one line. |
| `.gate-search` | Search input, category select, reset, and search button. |
| `.gate-empty` | Dashed empty-state container with SVG emblem. |

## Landing page

`/` opens with the RePair lockup, then the idea, why it matters, how the exchange works, and the bigger picture. Sign-in and register are real links under the lockup. The landing page does not explain duties. Interface copy does not say I-STEM. The lockup image keeps the supplied artwork.

## Development sign-in

A small vertical control sits on the right edge of `/login` only. It is rendered when `GET /api/dev/bench` returns institutes. That route, and `POST /api/dev/login`, answer 404 when `APP_ENV` is production or `SEED_DEMO` is off. Do not put this control on the landing page, the setup page, or the working screens.

## Signed-in home & directories

`/home` opens with the search bar and two stacked **Netflix-style horizontal carousels**: **Listed instruments** and **Asked for**. Each row scrolls horizontally via snap-scroll or `‹` / `›` controls and provides a **"See more"** action:
- **Listed** `"See more"` opens `/directory` (full paginated searchable grid of listed instruments from other institutes).
- **Asked for** `"See more"` opens `/asked-for` (full paginated searchable grid of open spare needs from other institutes).

The signed-in header holds Back, the brand logo link to `/home`, Home, Buy a spare, Sell a spare, the notice bell, Profile, and Sign out (collapsing cleanly into a mobile menu below 900px). Profile holds bordered navigation choices for equipment, people, requests, approvals, and notices, followed by the institute's equipment bands.

## What not to do

- Do not send a signed-out visitor to `/login` as the first screen. `/` is the landing page.
- Do not recolour a screen with a new navy, grey, or orange.
- Do not use the amber as body text or as a focus ring.
- Do not write “I-STEM” in interface copy.
- Do not explain duties on the landing page.
