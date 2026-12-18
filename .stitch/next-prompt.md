---
page: scanner
---
Redesign the LabelLens primary Scanner workspace (`/`) featuring an asymmetric two-column desktop layout:
- Left/Main column: Clean mode switcher (Barcode Scan, Search Product, Photo Label OCR) with live camera viewfinder frame + torch toggle, product name search results grid, and multi-photo drop zones (Front/Ingredients + Nutrition Table).
- Right rail (desktop): Compact Quick Tips, active profile/dietary filter chip summary (or Guest Quick Scan badge), and recent 3 scans shortcut list.

**DESIGN SYSTEM (REQUIRED):**
Design a calm, clinical-yet-warm nutrition analyzer web app called LabelLens.
Canvas background: #F6F7F4 (warm alabaster). Cards: #FFFFFF with 1px #E2E6DE border and 20px border-radius, subtle diffused shadow.
Primary ink: #151B16. Secondary ink: #5A655D. Primary accent: #0F7657 (botanical emerald, hover #0B5C44, soft #E8F5EF).
Semantic nutrition colors ONLY for grades/verdicts: A/Safe #15803D, B #4D7C0F, C/Limit #B45309, D #C2410C, E/Avoid #B91C1C.
Typography: Plus Jakarta Sans for headings and UI, JetBrains Mono (tabular-nums) for nutrition facts, scores, barcodes, and daily budgets.
Never use Inter, pure black (#000000), purple/neon glows, emojis, or fabricated placeholder metrics.
Desktop: sticky frosted top navigation (Scan, Daily Log, History, Compare, Profile). Mobile (<768px): fixed bottom tab bar with 44px+ touch targets.

**Page Structure:**
1. Sticky frosted header with LabelLens brand mark, primary links, active profile switcher pill
2. Left-aligned workspace headline with concise subtitle and Guest/Active Profile status chip
3. Segmented mode control: Barcode Scan | Search by Name | Photo Label OCR
4. Interactive scanner/search/upload card with clear inline error states and review form
5. Right rail with active dietary guardrails & quick sample actions
6. Mobile fixed bottom navigation bar (<768px)
