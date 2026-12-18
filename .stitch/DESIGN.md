# Design System: LabelLens

## 1. Visual Theme & Atmosphere
LabelLens feels like a calm, trustworthy **modern nutrition lab in your pocket** — clinical clarity paired with fresh botanical warmth.
- **Density:** Daily App Balanced (`5/10`) on scanning and onboarding views; Structured Analytical (`6/10`) on Results, Compare, and Daily Log views.
- **Variance:** Offset Asymmetric (`5/10`) — left-aligned workspace headers, split hero/scanner panels, bento-style summary cards rather than monotonous equal-column grids.
- **Motion:** Fluid CSS (`5/10`) — crisp cubic-bezier spring feel on tabs, cards, buttons, and drawer reveals, strictly animating `transform` and `opacity`.

## 2. Color Palette & Roles
- **Canvas Alabaster** (`#F6F7F4`) — Primary page background with subtle organic warmth.
- **Pure Surface** (`#FFFFFF`) — Elevated cards, sheets, tables, and form containers.
- **Subtle Well** (`#EEF1EB`) — Segmented controls, quiet metadata chips, and table headers.
- **Charcoal Ink** (`#151B16`) — Primary headings, product names, and strong values (never pure `#000000`).
- **Muted Moss** (`#5A655D`) — Secondary descriptions, helper text, and captions.
- **Whisper Border** (`#E2E6DE`) — 1px structural borders and dividers tinted to the canvas.
- **Botanical Emerald** (`#0F7657`, hover `#0B5C44`, soft `#E8F5EF`) — Single primary accent for primary CTAs, active tabs, focus rings, and safe-state emphasis.

### Functional Semantic Colors (Nutrition & Safety Only)
- **Grade A / Safe:** `#15803D` (tint `#ECFDF3`, border `#BBF7D0`)
- **Grade B:** `#4D7C0F` (tint `#F7FEE7`, border `#D9F99D`)
- **Grade C / Limit:** `#B45309` (tint `#FFFBEB`, border `#FDE68A`)
- **Grade D:** `#C2410C` (tint `#FFF7ED`, border `#FED7AA`)
- **Grade E / Avoid:** `#B91C1C` (tint `#FEF2F2`, border `#FECACA`)
- **Incomplete / Neutral:** `#475569` (tint `#F1F5F9`, border `#CBD5E1`)

## 3. Typography Rules
- **Display & UI:** `Plus Jakarta Sans` — Track-tight headings (`-0.025em`), hierarchy via weight (`600–800`) and contrast instead of oversized text.
- **Numeric & Data Mono:** `JetBrains Mono` with `tabular-nums` — Nutrition values (`g`, `mg`, `kcal`), Nutri-Score digits, barcodes, serving weights, timestamps, and BMI.
- **Body Readability:** `14px–15px` base, `1.55` leading, `65ch` max line length on explanatory copy.
- **Banned:** `Inter`, generic serif fonts, pure black text, neon/gradient headline text.

## 4. Component Stylings
- **Buttons:** Rounded (`12px`), flat with subtle tactile press (`active:scale-[0.98]`), minimum `44px` tap height on primary mobile actions. No neon outer glows.
- **Cards:** Clean white surfaces with `1px` Whisper Border (`#E2E6DE`), generously rounded corners (`20px–24px`), diffused canvas-tinted shadow (`0 1px 3px rgba(21,27,22,0.04), 0 8px 24px -12px rgba(21,27,22,0.06)`).
- **Inputs & Forms:** Clear label above input, optional helper hint, inline error below. High-contrast Emerald focus ring (`2px`). No floating labels.
- **Segmented Controls:** Pill/well container (`#EEF1EB`) with crisp white elevated active segment.
- **Loaders:** Layout-matched skeletal shimmer blocks for async cards and tables.
- **Empty States:** Purposeful icon composition, short helpful line, and one direct CTA button.
- **Badges & Pills:** Compact pill labels for `NOVA 1–4`, `Vegan / Vegetarian`, `Palm-Oil Free`, `Groq Vision`, `Browser AI`, `Contains` vs `May Contain`.

## 5. Layout Principles
- **App Shell:** Sticky frosted desktop header (`max-w-6xl`) + clean single-row mobile **bottom navigation bar** (`Scan`, `Log`, `History`, `Compare`, `Profile`) for one-handed grocery store use.
- **Grid-First:** CSS Grid over flexbox percentage math; `max-w-6xl` on analytical pages (History, Compare, Log), `max-w-5xl` on Results, `max-w-4xl` on Scanner & Profile.
- **Viewport Safety:** Always `min-h-[100dvh]`, strict single-column collapse below `768px`, zero horizontal page overflow.
- **Touch Targets:** Minimum `44px` interactive height for all mobile buttons, tabs, and checkboxes.

## 6. Design System Notes for Stitch Generation
```text
Design a calm, clinical-yet-warm nutrition analyzer web app called LabelLens.
Canvas background: #F6F7F4 (warm alabaster). Cards: #FFFFFF with 1px #E2E6DE border and 20px border-radius, subtle diffused shadow.
Primary ink: #151B16. Secondary ink: #5A655D. Primary accent: #0F7657 (botanical emerald, hover #0B5C44, soft #E8F5EF).
Semantic nutrition colors ONLY for grades/verdicts: A/Safe #15803D, B #4D7C0F, C/Limit #B45309, D #C2410C, E/Avoid #B91C1C.
Typography: Plus Jakarta Sans for headings and UI, JetBrains Mono (tabular-nums) for nutrition facts, scores, barcodes, and daily budgets.
Never use Inter, pure black (#000000), purple/neon glows, emojis, or fabricated placeholder metrics.
Desktop: sticky frosted top navigation (Scan, Daily Log, History, Compare, Profile). Mobile (<768px): fixed bottom tab bar with 44px+ touch targets.
```

## 7. Anti-Patterns (Banned)
- No emojis in UI copy or headings.
- No purple/blue AI neon gradients or glowing buttons.
- No `Inter` font or generic serif fonts.
- No pure `#000000` backgrounds or harsh black borders.
- No overlapping floating elements or cluttered badge walls.
- No fake statistics, uptime numbers, or AI marketing clichés ("Seamless", "Unleash", "Elevate").
