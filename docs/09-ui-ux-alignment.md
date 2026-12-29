# UI/UX Specification Alignment Notes (v1.0)

Quick reference capturing mandatory UI/UX rules from the approved **UI/UX Specification v1.0** for Phases 1, 2, and 5 QA:

- **Design Direction:** Premium Corporate + Modern Technology. Default **light theme** (`#FFFFFF`); subtle optional **dark theme** (`#0B0D11`, `#D1AE6B`, `#C4C6CB`).
- **Typography:** `Sora` (headings) + `Inter` (body/UI/buttons). Restrained border radius (controls `6–8px`, cards `10–14px`, panels `14–18px`). Subtle borders over heavy shadows.
- **Icons:** One consistent outline SVG icon style (e.g. Lucide). **No emojis** as UI icons. Icon-only buttons require `aria-label`.
- **Logo Assets:** `static/images/lukexx-logo-full.jpg` and `lukexx-logo-mark.jpg` — preserve proportions, never distort or recreate as plain text. Prepare clean background-removed PNG / favicon variants in Phase 1.
- **Authenticity Rule:** **Do not invent testimonials, statistics, certifications, or company contact info.** Hide Testimonials if none are approved.
- **Navigation Counts:**
  - **Public (6 items):** Home · About · Services · Business Growth · Contact · Client Portal *(visually distinct)*
  - **Client Portal (8 items):** Overview · My Services · My Businesses · Payments · Documents · Appointments · Support · My Account *(Notifications in header; Compliance & Growth contextual)*
  - **Admin Dashboard (11 items):** Overview · Clients · Services & Applications · Businesses · Payments · Documents · Tasks & Appointments · Support · Website Content · Reports · Settings *(permission-filtered)*
- **Homepage Order:** Header → Hero (*Your Business Growth Starts Here.*) → Intro (*One partner. From business idea to business growth.*) → 5 Service Categories → Why Choose Lukexx → Business Journey (5 stages) → How It Works (5 steps) → Testimonials *(hidden if none approved)* → FAQs (accordion) → Final CTA (*Ready to Build Something Stronger?*) → Footer.
- **Every Screen Must Answer:** (1) Where am I? (2) What can I do here? (3) What should I do next?
- **States Required:** Loading (prevent double-submit), Success, Error (helpful, no stack traces), Empty (guiding next action), Confirmation dialogs for important/destructive actions.
