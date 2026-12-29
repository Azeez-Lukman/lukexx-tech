# Design System Specification

**Document ID:** UI-001  
**Version:** 1.0  
**Status:** Phase 0 Baseline  
**Direction:** Premium Corporate + Modern Technology  

---

## 1. Brand Assets
- **Primary Logo (Full Lockup):** `static/images/lukexx-logo-full.jpg` (gold geometric star emblem + silver `LUKEXX` + gold `TECHNOLOGY` on `#000000` black background).
- **Standalone Emblem Mark:** `static/images/lukexx-logo-mark.jpg` (gold geometric star on `#000000` black background).
- **Implementation Note:** Because both supplied originals are JPGs on solid black backgrounds, Phase 1 should inspect them and prepare clean transparent-background PNG / favicon variants (or use them purposefully on dark `#0B0D11` / `#000000` containers) without altering the brand mark.

## 2. Colour Tokens

### Light Theme (Default)
| Token | Hex | Usage |
|---|---|---|
| `--bg-primary` | `#FFFFFF` | Main page backgrounds |
| `--bg-subtle` | `#F7F7F8` | Subtle section contrast / table headers |
| `--surface-border` | `#E8E8E8` | Borders, dividers, subtle cards (Brand Silver) |
| `--text-primary` | `#17191E` | Headings & primary body text (Brand Charcoal) |
| `--text-secondary` | `#4B505A` | Supporting prose & labels |
| `--brand-gold` | `#C6A15B` | Accents, active indicators, key highlights |
| `--brand-gold-hover` | `#B08D4A` | Hover state for gold accents |

### Dark Theme (Optional Toggle)
| Token | Hex | Usage |
|---|---|---|
| `--bg-primary` | `#0B0D11` | Main dark background |
| `--bg-surface` | `#17191E` | Cards, navbars, elevated panels |
| `--surface-border` | `#262932` | Subtle dark borders |
| `--text-primary` | `#F4F5F7` | Headings & high-contrast text |
| `--text-secondary` | `#C4C6CB` | Dark Theme Silver supporting text |
| `--brand-gold` | `#D1AE6B` | Dark Theme Gold accents |

### Semantic Status Colours (Accessible Contrast)
- **Success / Completed / Confirmed:** `#15803D` (text/icon) on `#DCFCE7` (light pill)
- **Warning / Pending / Awaiting Info:** `#B45309` on `#FEF3C7`
- **Danger / Rejected / Overdue:** `#B91C1C` on `#FEE2E2`
- **Info / In Progress / Under Review:** `#1D4ED8` on `#DBEAFE`
- **Neutral / Draft / Closed:** `#4B505A` on `#E8E8E8`

## 3. Typography
- **Headings:** `Sora` (weights: 500, 600, 700)
- **Body & UI:** `Inter` (weights: 400, 500, 600)
- **Scale:**
  - H1: `clamp(2rem, 4vw, 3.25rem)` / tight tracking
  - H2: `clamp(1.5rem, 3vw, 2.25rem)`
  - H3: `1.25rem` – `1.5rem`
  - Body: `1rem` (16px), line-height `1.6`
  - UI Small / Meta: `0.875rem` (14px)
  - Badges / Captions: `0.75rem` (12px)

## 4. Layout & UX Rules
- **Spacing:** Generous whitespace; max container width `1280px` (`max-w-7xl`) for public site, fluid workspace layout for portal/admin.
- **Border Radius:** Consistent `rounded-lg` (8px) for inputs/buttons, `rounded-xl` (12px) for cards, `rounded-full` for status pills.
- **Motion:** Subtle, purposeful transitions (`150–250ms ease`). Respect `prefers-reduced-motion`.
- **Responsive / Mobile-First:**
  - Breakpoints: `sm: 640px`, `md: 768px`, `lg: 1024px`, `xl: 1280px`.
  - Touch targets minimum `44×44px` on mobile.
  - Data tables collapse gracefully into card lists on small screens.
- **Accessibility:**
  - Visible keyboard focus rings (`ring-2 ring-[#C6A15B]`).
  - Proper `<label>` associations and helpful inline validation.
  - Note: For small text links/buttons, avoid light gold on white — use Charcoal (`#17191E`) text with Gold accents/borders or dark text on Gold buttons to maintain WCAG AA contrast.

## 5. Core Reusable Components (Built in Phases 1–2)
- Header / Mobile Drawer / Footer / Theme Switcher
- Button (Primary Charcoal, Accent Gold, Secondary Outline, Ghost, Danger)
- Form Field (Input, Select, Textarea, File Upload Dropzone with validation hint)
- Card & KPI Stat Card
- Status Badge & Progress Stepper
- Tabs, Accordion, Modal, Slide-over Drawer
- Responsive Data Table + Empty State + Toast Alerts
