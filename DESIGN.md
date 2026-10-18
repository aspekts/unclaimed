---
name: Unclaimed
description: Estimate-only entitlement action planner. Calm, credible, category-standard product UI.
colors:
  brand-blue: "#1F5FBF"
  brand-blue-hover: "#184C99"
  brand-blue-deep: "#133C7A"
  brand-blue-tint: "#EAF1FB"
  brand-blue-tint-border: "#AFC6EC"
  brand-blue-line: "#C7D7F0"
  brand-blue-soft: "#6F95D6"
  info-bg: "#EEF3FB"
  info-border: "#C3D3EE"
  ink: "#111318"
  ink-soft: "#1F2329"
  text-strong: "#3D434D"
  text-muted: "#555C67"
  text-subtle: "#6B727D"
  border-control: "#8A919B"
  border-mid: "#B4B9C1"
  border: "#D6D9DE"
  divider: "#E4E6EA"
  tint: "#EEF0F3"
  ground: "#F6F7F9"
  surface-alt: "#FAFAFB"
  surface: "#FFFFFF"
  caution-bg: "#FFF6E8"
  caution-border: "#F0CF94"
  caution-ink: "#5C3B00"
  caution-icon: "#8F5A00"
  error: "#B42318"
  error-ink: "#912018"
  error-deep: "#6A150F"
  error-bg: "#FEF0EE"
  error-border: "#F2B8B0"
typography:
  figure:
    fontFamily: "'Inter', -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
    fontSize: "60px"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "-0.03em"
    fontFeature: "tnum"
  display:
    fontFamily: "'Inter', -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
    fontSize: "52px"
    fontWeight: 600
    lineHeight: 1.06
    letterSpacing: "-0.025em"
  headline:
    fontFamily: "'Inter', -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
    fontSize: "40px"
    fontWeight: 600
    lineHeight: 1.12
    letterSpacing: "-0.025em"
  headline-sm:
    fontFamily: "'Inter', -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
    fontSize: "36px"
    fontWeight: 600
    lineHeight: 1.15
    letterSpacing: "-0.02em"
  title-lg:
    fontFamily: "'Inter', -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
    fontSize: "28px"
    fontWeight: 600
    lineHeight: 1.15
    letterSpacing: "-0.015em"
  title:
    fontFamily: "'Inter', -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
    fontSize: "22px"
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "-0.01em"
  body-lg:
    fontFamily: "'Inter', -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
    fontSize: "18px"
    fontWeight: 400
    lineHeight: 1.55
  body:
    fontFamily: "'Inter', -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.55
    fontFeature: "tnum"
  body-sm:
    fontFamily: "'Inter', -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.5
  caption:
    fontFamily: "'Inter', -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.5
  tag:
    fontFamily: "'Inter', -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
    fontSize: "13px"
    fontWeight: 600
    lineHeight: 1.5
rounded:
  chip: "4px"
  sm: "6px"
  lg: "10px"
  full: "999px"
spacing:
  space-4: "4px"
  space-6: "6px"
  space-8: "8px"
  space-10: "10px"
  space-12: "12px"
  space-16: "16px"
  space-20: "20px"
  space-24: "24px"
  space-32: "32px"
  space-40: "40px"
  space-48: "48px"
components:
  button-primary:
    backgroundColor: "{colors.brand-blue}"
    textColor: "{colors.surface}"
    rounded: "{rounded.sm}"
    padding: "0 20px"
    height: "48px"
  button-primary-hover:
    backgroundColor: "{colors.brand-blue-hover}"
    textColor: "{colors.surface}"
  button-primary-hero:
    backgroundColor: "{colors.brand-blue}"
    textColor: "{colors.surface}"
    rounded: "{rounded.sm}"
    padding: "0 28px"
    height: "56px"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.brand-blue}"
    rounded: "{rounded.sm}"
    padding: "0 20px"
    height: "48px"
  button-secondary-hover:
    backgroundColor: "{colors.brand-blue-tint}"
    textColor: "{colors.brand-blue-hover}"
  button-utility:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "0 16px"
    height: "44px"
  link-action:
    textColor: "{colors.brand-blue}"
    rounded: "{rounded.sm}"
    height: "44px"
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: "18px 20px"
  panel-recessed:
    backgroundColor: "{colors.surface-alt}"
    rounded: "{rounded.lg}"
  chip-status:
    backgroundColor: "{colors.brand-blue-tint}"
    textColor: "{colors.brand-blue-deep}"
    rounded: "{rounded.chip}"
    padding: "2px 10px"
  chip-caution:
    backgroundColor: "{colors.caution-bg}"
    textColor: "{colors.caution-ink}"
    rounded: "{rounded.chip}"
    padding: "2px 10px 2px 8px"
  tag-official-rule:
    backgroundColor: "{colors.brand-blue-tint}"
    textColor: "{colors.brand-blue-deep}"
    typography: "{typography.tag}"
    rounded: "{rounded.sm}"
    padding: "1px 8px"
  tag-model-estimate:
    backgroundColor: "{colors.tint}"
    textColor: "{colors.text-strong}"
    typography: "{typography.tag}"
    rounded: "{rounded.sm}"
    padding: "1px 8px"
  sample-banner:
    backgroundColor: "{colors.tint}"
    textColor: "{colors.ink-soft}"
  sample-tag:
    backgroundColor: "{colors.text-strong}"
    textColor: "{colors.surface}"
    rounded: "{rounded.chip}"
    padding: "2px 10px"
  notice-info:
    backgroundColor: "{colors.info-bg}"
    textColor: "{colors.brand-blue-deep}"
    rounded: "{rounded.lg}"
  notice-caution:
    backgroundColor: "{colors.caution-bg}"
    textColor: "{colors.caution-ink}"
    rounded: "{rounded.lg}"
  notice-error:
    backgroundColor: "{colors.error-bg}"
    textColor: "{colors.error-ink}"
    rounded: "{rounded.lg}"
  input-text:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    height: "52px"
    padding: "0 14px"
  input-text-disabled:
    backgroundColor: "{colors.tint}"
    textColor: "{colors.text-subtle}"
  step-marker:
    backgroundColor: "{colors.brand-blue}"
    textColor: "{colors.surface}"
    rounded: "{rounded.full}"
    size: "44px"
---

# Design System: Unclaimed

<!-- Recorded from the shipped build: docs/Unclaimed prototype.html (17 screens, reskin direction "standard", 17 October 2026). Tokens are normative. Where this file and the build disagree, the build was measured and this file says so. -->

## Overview

**Creative North Star: "The Straight Answer"**

Unclaimed follows the category standard and plays it straight. It is cool, quiet product UI built to the craft bar of Stripe, Linear and Monzo. Every screen tells Jamie which three things to claim, in what order, and under which conditions, and nothing decorative reads before that answer. The world is a cool neutral ramp on white surfaces, one public-service blue that marks every action, and Inter at three weights with tabular figures. Depth comes from 1px rules and a soft shadow.

This system replaced the prototype's civic-fintech default, which used forest green, a heavy grotesk at 800, pills everywhere and green-tinted greys. The replacement is deliberate. Do not drift back to the old look (see Do's and Don'ts).

Density is calm. Body text is 17px, controls are tall (44 to 56px), and long copy is held to about 56 to 70 characters. Colour carries meaning only alongside text: amber means caution, red means error, slate means sample data, and blue means "you can act here".

**Key Characteristics:**
- Cool neutral ramp from near-black ink to a pale cool-grey ground, with pure white surfaces.
- One brand blue for actions, links, focus, selection, caret and native controls.
- Inter 400/500/600 only. Weight 600 does nearly all the emphasis work. Numerals are tabular everywhere.
- Three corner radii: 4px chips, 6px controls (buttons, inputs, tags, nav rows), 10px panels. Circles appear only on equal-sided marks.
- 1px hairline rules, with a barely-there shadow on cards and deep shadows only on the drawer and modal dialogs.

## Colors

The palette is a cool, slightly blue-leaning neutral ramp with one saturated blue. Two semantic families (amber, red) appear only when their meaning applies.

### Primary
- **Public-Service Blue** (`brand-blue`): primary buttons, text links, the focus ring, the selected sample card's border, step markers, radio and checkbox fills (through `accent-color`), the caret, and the logo tile. It is the only saturated colour that shows up without a reason.
- **Pressed Blue** (`brand-blue-hover`): hover state for primary buttons and links, and hover text on secondary buttons.
- **Deep Blue** (`brand-blue-deep`): text on blue tints, such as status chips, the coverage notice, the estimate notice and official-rule tags.
- **Blue Wash** (`brand-blue-tint`): the selected-card fill, secondary-button hover, chip fill and text selection background. It is never used as a full page ground.
- **Blue Wash Border / Blue Line** (`brand-blue-tint-border`, `brand-blue-line`): 1px edges on blue chips and tags, and the hatched "pending" segment of the council-tax bar.
- **Soft Blue** (`brand-blue-soft`): used only for the inner ear of the capybara logo mark and the hatched pending segment of the council-tax bar. Never use it for text: it is 3.02:1 on white.
- **Info Wash** (`info-bg`, `info-border`): the privacy strip and informational notices, with Deep Blue text.

### Neutral
- **Ink** (`ink`): headings, body text, the £ figures and the logo wordmark. The headline range is set in ink, not brand colour.
- **Ink Soft** (`ink-soft`): text in the sample-data banner and secondary dark text.
- **Strong Grey** (`text-strong`): supporting copy, labels, the sample-data tag fill, and Alex's avatar.
- **Muted Grey** (`text-muted`): hints, meta lines, captions and "a year" units.
- **Subtle Grey** (`text-subtle`): decorative icon strokes such as the journey arrows, and disabled input text only. It is not a body-text colour.
- **Control Edge** (`border-control`): the 1.5px border on utility buttons and other interactive outlines. This is the lowest-contrast control boundary that passes (3.18:1 on white).
- **Mid Rule** (`border-mid`): static borders on neutral tags and disabled fields.
- **Rule** (`border`): the 1px border on cards and panels.
- **Divider** (`divider`): rows inside lists and header bottoms.
- **Tint** (`tint`): neutral chips, icon tiles, hover fill on nav rows, the sample-data banner and disabled fields.
- **Ground** (`ground`): the page background.
- **Surface Alt** (`surface-alt`): recessed panels such as "What we check" and drawer footers.
- **Surface** (`surface`): cards, header and inputs.

### Semantic
- **Caution Amber** (`caution-bg`, `caution-border`, `caution-ink`, `caution-icon`): the "Conditional" chip, "Adjusted estimate" notices and the provider-unavailable mark. It is never used for emphasis or decoration.
- **Error Red** (`error`, `error-ink`, `error-deep`, `error-bg`, `error-border`): validation errors only. It covers the 2px field border, the error summary, the error message text and the error-summary links. It is never used for debt, money owed or alarm.
- **Sample Slate**: sample and synthetic data use the neutral ramp, with a Tint banner, a Strong Grey "SAMPLE DATA" tag and Ink Soft text (see the `sample-banner` and `sample-tag` components). Sample data has no hue of its own, so it can never be mistaken for a status.

### Status vocabulary
Each status chip pairs a text label with an icon, so colour is never the only signal.
- `curated_official_rule` uses the "Official rule" tag (blue wash, deep blue text).
- `model_estimate` uses the "Model estimate" tag (tint, strong grey text).
- `synthetic` uses Sample Slate.
- Eligibility: "Eligible" uses a blue chip with a check icon. "Conditional" uses an amber chip with a half-filled circle icon.
- `stale` and `conflict` are not drawn in the build yet. Provisionally, they take the caution family with a text label, because amber is the only colour reserved for "check this".

### Contrast (measured)
All 47 role pairs in the build pass WCAG 2.2 AA (41 text pairs at 4.5:1 or above, 6 UI pairs at 3:1 or above).
- The lowest text pair is brand blue on Tint, at 5.34:1.
- The lowest control-border pair is Control Edge on white, at 3.18:1.
- Caution icon on caution wash is 5.40:1.
- Brand blue on white is 6.09:1.

Mid Rule (1.97:1 on white) is **not** a control boundary. Where the build uses it on a control, that is listed under Known Open Issues.

### Named Rules
**The One Blue Rule.** Brand blue means "you can act here" or "this is focused/selected". It is never decoration, never a headline colour and never a section fill.

**The Meaning-Only Hue Rule.** Amber appears only for caution and red only for errors. If a screen has no caution and no error, it has no warm colour.

**The No-Hue Sample Rule.** Sample and synthetic data are marked with neutral slate and the words "SAMPLE DATA", never with a brand or status hue.

## Typography

**Font:** Inter, self-hosted. It ships as a latin-subset variable woff2 (weights 400 to 600) embedded in the bundle with `font-display: swap`, and the SIL OFL notice is carried in the artifact. The fallback stack is `-apple-system, 'Segoe UI', Roboto, Arial, sans-serif`. No third-party font CDN is used at runtime.

**Character:** Neutral, compact and engineered. Weight does the work instead of size jumps. Display sizes tighten their tracking, and body text keeps the default.

### Hierarchy
- **Figure** (600, 60px, line height 1, -0.03em, tabular): the headline £ range on the plan, in ink. On cards, money figures sit at the title-lg/26px step with -0.01em tracking.
- **Display** (600, 52px, 1.06, -0.025em, balanced wrapping): the S1 question headline, used once per journey.
- **Headline** (600, 40px, 1.12, -0.025em): page titles on results screens. **Headline-sm** (600, 36px, 1.15, -0.02em) is for intake page titles. The error-screen title sits between the two (32px, 1.2, -0.02em).
- **Title-lg** (600, 26 to 28px, 1.15, -0.01 to -0.02em): section headings ("Do these in order") and the drawer title.
- **Title** (600, 19 to 22px): card titles, persona names and the wordmark.
- **Body** (400, 17px, 1.55, tabular figures): the root text style. **Body-lg** (18px) is for intro copy and input values.
- **Body-sm / Caption** (400, 15px / 14px): hints, meta lines and card sub-copy, in Strong or Muted Grey.
- **Tag** (600, 13px): provenance tags.

### Named Rules
**The Three-Weight Rule.** Only 400, 500 and 600 exist. Weights 700 and 800 are retired. Emphasis comes from 600, never from going heavier.

**The Tabular Money Rule.** `font-variant-numeric: tabular-nums` is set on the document root, so every £ figure, range and count aligns in columns.

**The Tight-Only-When-Large Rule.** Negative tracking appears only at 22px and above (-0.01em to -0.03em). Text at body size and below keeps normal tracking.

## Layout

- **Container:** content sits in a centred column with a 1200px maximum width and 40px side gutters on desktop. Long-form copy is capped at 56 to 70 characters.
- **Responsive behaviour:** the layout is intrinsic, not breakpoint-driven. Grids use `auto-fit` with `minmax(min(420px, 100%), 1fr)`, and panel padding uses `clamp()`. At 390px, two-column areas stack into one column and header items wrap onto a second row. The fixed prototype placement is binding (see PRODUCT.md), so new screens extend these patterns rather than re-flowing them. The landing page is the one exception (see Landing).
- **Spacing rhythm:** the build mostly uses 8, 12 and 6px gaps, then 10 and 16px; 20/24/32/40/48px separate sections. Card padding runs 18–22px × 20–30px. Hero panels use 48px × 56px.
- **Touch targets:** primary actions are 52 to 56px tall. Standard buttons are 48px. Utility buttons, text-link actions and the close control are 44px. Inline source links are no shorter than 36px.

## Elevation & Depth

The world is mostly flat. Depth comes from tonal layers (ground, then white surface, then recessed surface-alt), 1px rules and a barely-visible shadow on cards. Shadows sit slightly below the element and are soft, never hard-edged.

### Shadow Vocabulary
- **Card rest** (`box-shadow: 0 1px 2px rgba(17, 19, 24, 0.04)`): plan cards and the main panel.
- **Drawer** (`box-shadow: -24px 0 56px rgba(17, 19, 24, 0.22)`): the "Why this?" side drawer only.
- **Modal** (`box-shadow: 0 24px 64px rgba(17, 19, 24, 0.28)`): centred modal dialogs, such as "Start again?".
- **Mascot bubble** (`box-shadow: 0 4px 12px -6px rgba(17, 19, 24, 0.18)`): the capybara's speech bubble only.

These are the `--shadow-*` variables in `apps/web/app/globals.css`, beside the `--radius-*` scale.

### Named Rules
**The Hairline Rule.** Separation is a 1px rule in Rule or Divider grey. Rules thicker than 1px are reserved for interactive edges (1.5px or 2px) and for the single 2px ink total rule in the council-tax breakdown.

## Shapes

- **Chips (4px, `rounded.chip`):** status chips, persona badges, the location chip, the sample-data tag and progress bars. These replace the old pills.
- **Controls (6px, `rounded.sm`):** every button (primary, secondary, utility, and the drawer close control), joined £-prefix inputs (6px on the outer corners), stepper nav rows, provenance tags, numbered list tiles, and the focus shape of text links and the logo link.
- **Panels (10px, `rounded.lg`):** cards, sample-household cards, notices, the drawer's source cards, and the 40 to 44px group-icon tiles.
- **Circles (`rounded.full`):** only on elements with equal width and height, such as step markers (44px), persona avatars (48px), stepper markers (28px), numbered conditions (24px), the error-screen icon (72px) and native radios.
- **Logo tile:** a 34px square with a 9px corner. This is part of the mark, not a system radius. Inside it, a white capybara in profile (ear, eye, nostril, a blue tie) bleeds off the bottom edge. Below 32px, drop the inner ear, mouth and tie.

**The Equal-Sides Circle Rule.** A fully round corner is allowed only on an element whose width equals its height. Anything with text running along it gets 4px, 6px or 10px.


## Components

### Wordmark
- **Lockup:** a 34px Public-Service Blue rounded square containing a white "U" stroke (3.2px, round caps) with a Soft Blue dot. The word "Unclaimed" sits to its right in Ink at 22px/600/-0.01em, with a 10px gap.
- **Usage:** top left of every header. It links to the start screen, with the accessible name "Unclaimed, back to start" and a 4px focus offset. The tile is decorative (`aria-hidden`). Do not recolour, outline, stretch or set it on a coloured ground. Do not pair it with any partner, council, sponsor or awarding-body mark.

### Group icons (six-group vocabulary)
- **Style:** 24-unit outline icons with a 2px stroke and round caps and joins, drawn at 22px in `currentColor`. They are always decorative and sit next to the group's text name.
- **Mapping:**
  - Universal Credit: wallet.
  - Scottish Child Payment: heart.
  - Council Tax Reduction: receipt.
  - Council-tax exemption / discount: house.
  - Broadband social tariff: wifi.
  - Young Persons' Free Bus Travel: bus.
- **Containers:** in the S1 "What we check" list, icons sit in a 44px white tile with a blue-wash border and blue stroke. In "Not included yet" items, they sit in a 40px Tint tile with Strong Grey stroke.
- **UI icons** (clock, hourglass, chevron, external link, pencil, lock, info, warning) share the same line style at 16 to 20px.

### Buttons
- **Shape:** 6px corners on all buttons.
- **Primary:** Public-Service Blue fill, white 600 text, 16 to 19px. Heights are 48px (cards), 52px (form footers, error screen) and 56px (S1 Start). A trailing arrow or external-link icon goes 8 to 12px after the label.
- **Secondary:** white fill, 2px blue border and blue text. On hover, Blue Wash fill and Pressed Blue text.
- **Utility** (header "Start again", "Back to your answers"): white fill, 1.5px Control Edge border and Ink text. On hover, the border turns Ink.
- **Text-link action** ("Edit your answers", "How we ordered these", "Back"): blue 600 text with a leading icon and a 44px minimum height. It underlines on hover.
- **Focus:** see Focus & interaction.

### Chips and tags
- **Status chips** (4px corners, 2px × 10px padding, 14 to 15px/600, leading icon): Eligible (blue), Conditional (amber), and neutral notes such as "Not ranked".
- **Provenance tags** (6px corners, 1px × 8px padding, 13px/600, 1px border): Official rule (blue) and Model estimate (neutral).
- **Location chip:** a 36px Tint chip with a pin icon. It is static, not a control.

### Cards / Containers
- **Corners:** 10px.
- **Background:** white on the ground. Nested reference panels use surface-alt.
- **Border:** 1px Rule. The selected sample card uses 2px blue with a Blue Wash fill. The unselected one uses a 2px neutral border.
- **Shadow:** card rest only.
- **Dependency box:** a dashed 1px Control Edge border on a Ground fill marks "Depends on step 1". Dashed edges mean "not yet": they appear only here and on not-yet-reachable stepper markers.

### Notices
Every notice has a leading icon, a bold lead-in sentence and normal-weight follow-up text, with 10px corners.
- **Info / estimate:** Info Wash with Deep Blue text. The estimate notice, "Estimate only — not an eligibility determination. Confirm with the awarding body before claiming.", sits above every result.
- **Caution:** caution wash, caution border, caution ink, caution-icon warning glyph.
- **Error summary:** error wash and error border. It holds a list of blue-outlined links in error-ink that jump to each field.
- **Privacy strip:** a full-width Info Wash band under the header.

### Inputs / Fields
- **Style:** 52px tall, white, 18px Ink text, 6px outer corners, with a grey "£" prefix cell joined to the field.
- **Error:** 2px Error Red border on both field and prefix, with a red-washed prefix cell and an error message linked through `aria-describedby`.
- **Disabled:** Tint fill, Subtle Grey text and Mid Rule border. It is paired with a "Not sure" checkbox that explains why it is disabled.
- **Radios and checkboxes:** native controls at 20 to 22px, coloured by `accent-color`.

### Navigation
- **Header:** a white bar with a 1px divider, the wordmark on the left and utilities on the right ("Get free advice" link, location chip, "Start again").
- **Intake stepper:** a vertical list of 48px rows with 6px corners.
  - Done steps get a filled blue 28px circle with a white capybara paw print (`Icon name="paw"`, four toes like his front feet). The row text and "(done)" carry the meaning.
  - The current step gets a white card row, a blue-outlined circle, `aria-current="step"` and 600 weight.
  - Upcoming steps get a grey-outlined circle (1.5px Control Edge, which is dashed when the step is not yet reachable).
  - Rows take a Tint fill on hover.
- **Plan steps:** 44px blue numbered circles joined by a 2px Blue Line rail.

### Focus & interaction
- **Focus ring:** `outline: 3px solid` Public-Service Blue. The offset is 2px on in-card controls, 3px on primary and form-footer buttons, 4px on the logo link, and 1px on text inputs. It appears on `:focus-visible` (on `:focus` for inputs) and is never removed.
- **Hover:**
  - Primary buttons go to Pressed Blue.
  - Secondary buttons go to Blue Wash.
  - Utility buttons get an Ink border.
  - Link cards get a blue border.
  - Text links underline.
  - Nav rows get a Tint fill.
- **Motion:** only the disclosure chevron (`transform 0.15s ease`, a 180° rotation) and the mascot (see Mascot) animate. Nothing else moves.
- **Browser surfaces:** `::selection` is Blue Wash with Ink text. `accent-color` and `caret-color` are Public-Service Blue. Links use a 1px underline offset by 0.18em.

### Mascot
The capybara (`components/Capybara.tsx`, drawn from `docs/capybara_v2.svg`) is the one character in the product. One component renders 17 poses. Standalone copies with hover motion embedded are in `docs/mascot/<pose>.svg`.

- **Placement:** four rules, and no others.
  - **Peek.** He stands behind the top-right edge of a screen's main card, using `<Peek>`. The card hides his feet, and the wrapper reserves headroom above the card, so he never sits on text or controls. He is 112px wide, or 84px under 480px. Used on the landing page's example plan (`wave`) and closing card (`pin`), every intake step via `FormStep mascot=` (`pin`, `household`, `money`, `support`, and for dynamic questions `poseFor(question)`: `ponder`, `count`, `clock`, `calendar` or `money`), Check your answers (`review`), and the plan total (`proud`, or `search` when there is nothing to claim).
  - **Spot.** On a status screen he stands centred above the heading, in place of the status icon: checking (`reading`, 132px), plan ready (`cheer`, 148px), problems (`sorry`, 104–112px), and next-question loading (`reading`) or failed (`sorry`). A loading spot fades in after 400ms, so a quick load doesn't flash him.
  - **Inline.** On the intake privacy line he is 40px (`hush`), in place of the shield icon.
  - **Guide (landing only).** In "Why these three" he walks the reader through the four trade-offs, one pose per point: `ponder` (support that can't be combined), `count` (a prerequisite uses a slot), `review` (one claim changes another) and `money` (only what's new counts). From 900px he stands at 168px in a sticky left column and changes pose as each point crosses the middle of the viewport (IntersectionObserver, no scroll listener). His 200px stage never resizes, so a pose change moves nothing. Below 900px the sticky figure is dropped and each point carries its own 56px pose beside its heading, with the paragraph full width below so the poses stay readable.
- **One per screen.** The inline `hush` is the only exception. The landing page is a long scroll, so there it is one per section (hero, trade-offs, closing card); on phones the guide's small per-point poses are the one place several share a section. He never sits inside a form, beside the £ figure, or on a red validation error. An intake step turns to `oops` (surprised, paw up toward the error summary), which acknowledges the error without playing it up.
- **Motion:** each pose has one reaction (for example, `cheer` raises its paws to beside the head). The reaction runs while the mouse is over him. Intake steps and Check your answers also play it shortly after arriving, then every 4s while the screen stays; plan ready (`cheer`) repeats every 3s. Everything else plays on hover only. `reading` scans its clipboard continuously as the loading signal. Under `prefers-reduced-motion` nothing plays by itself, and hover jumps straight to the end pose.
- **Colour:** fur `#C9AA8B`, outline `#3A2A1A` and paw shade `#8A6A4D` are mascot-only, never UI colours. His tie and held props use Public-Service Blue on white and greys from the cool ramp. There is no gold coin and no warm accent.
- **Speech bubble:** on an intake step that needs a clarification, he says it (`FormStep say=`, rendered by `<Peek say>`).
  - **Drawn like him:** white fill, a 2.5px border in his outline colour `#3A2A1A` (allowed here because the bubble is part of the mascot), 18px corners, a soft shadow and a curved tail that joins the outline without a seam. Text is Ink at 15px (14px on phones), with the first sentence at 600. No icon, no tint.
  - **Placement:** to his left, tail at his mouth, 8px clear of the card. Screens that speak reserve the room above the card (104px, or 134px on phones), so a message appearing or changing never moves the card. Only past that (320px or 200% zoom) does the room grow, and it still never overlaps.
  - **Motion:** it pops out of the tail (380ms, exponential ease-out) 500ms after arrival and again when its message changes. It is never dismissed or timed out.
  - **Where:** step 1 always speaks about council coverage (it replaces the in-card coverage notice), step 2 about unknown earnings, and step 4 about unsure existing support. Step 3, follow-up questions and review have none, because their ledes and hints already answer the question. A follow-up question shows the API's `impact_note` as a quieter line (16px, Muted text) under its `why` lede.
  - **Length:** a bold lead-in plus one sentence. Anything longer belongs in the card.
- **Accessibility:** always `aria-hidden`. The bubble is real text in a `role="status"` region, so a changed message is announced. Headings and copy carry the meaning, and the page reads the same without him.
- **Tone:** `cheer` and `proud` celebrate having a plan, never an amount of money.
- **Easter egg:** clicking or tapping a peeking capybara three times quickly (within 700ms of each other) drops a yuzu on his head, after the onsen capybara. It drops, squashes and settles while he plays his reaction, and under reduced motion it just appears. It stays on every peeking capybara for the rest of the visit, but it is held in memory only, so a reload clears it. It never appears on status screens. Its yellow `#F4C542`, pores `#C9971C` and leaf `#5E8C3A` are the only exception to "no warm accent", and only on the yuzu.

### Plan PDF
"Save as PDF", a link-style button beside "Source status" on the plan, opens the browser's print dialog. `components/PlanPrint.tsx` is the A4 document it prints. It is hidden on screen, and printing hides the screen plan and every dialog (`.print-only` / `.no-print` in `globals.css`). It needs no route, file library or API call: it prints the result already in memory, so Ctrl+P makes the same PDF.
- **Structure:** one header (logo, "Your support plan · Created {date}", and a "SAMPLE DATA" tag on samples), then three parts that flow onto as many pages as the plan needs, ruled apart:
  - **The plan:** title, notice, headline range and the ranked steps. Each step has a "How to apply" line (printed URL, or the first referral) and a hand-tick "Applied on ____" box.
  - **Each step in detail:** assumptions, ongoing duties and risks ("None noted." when empty), the dependency box, the exclusive-group note, source tags and who decides, then the council tax table: the three liability figures from the assessment, verbatim, as on screen.
  - **How we worked it out:** what you told us, how the steps were ordered and its uncalibrated caveat, missing or omitted support, sources, free advice, and a version line that says the document holds no name, address or postcode.
- **Pages:** A4, with `@page` margins of 12/14/16mm. Every page footer carries the exact estimate notice and "Page X of Y", using `@page` margin boxes, which Chromium shows; the notice also sits in the body for other browsers. Cards, tables, boxes and part intros never split or end a page.
- **Type and ink:** same tokens as the app. Body text is 13px or larger, chips and tags print at 12px, and figures use tabular numbers. Colour is printed exactly (`print-color-adjust: exact`), and every status also has a text label, so the PDF reads in greyscale.

### Landing
Released from the prototype layout on 18 October 2026, landing scope only (PRODUCT.md). It uses only the tokens and components above; no new tokens were added. Its job is to make the differentiator legible: we compare every combination that could be claimed together, keep the best three, and say what each one beat.

- **Hero:** a left-aligned question (Display, 52px) with the Glasgow City location chip, a two-sentence lede, the Start button (to `/check/ready`) and one line of small print linking the estimate footnote. On the right, a recorded answer in miniature: "Jamie's three, as an example", with the SAMPLE DATA tag, the exact estimate notice above the figures, three ranked rows (ink rank circles, not blue, because nothing in it is actionable) and a foot line naming how many combinations were compared and what was left out. The `wave` Peek stands on that card.
- **Why these three:** a full-width white band (the only surface change on the page). It has an intro, then four trade-off points in a single column of hairline-separated items, each with a Title heading and one paragraph, led by the Guide mascot. The first point holds the worked example "Why the single person discount, not Council Tax Reduction?": a recessed Surface Alt panel with the sample tag, two side-by-side outcomes ("In the plan" blue chip, "Left out, with the reason" neutral chip; unknown values read "Not enough verified information to estimate") and the backend's own template sentence quoted verbatim. The band closes with the number of combinations compared and why the plan has three.
- **Six groups:** a plain auto-fit list (icon in Strong Grey, name, blurb). No tiles and no rules between rows.
- **Sample households:** radio cards with the radio leading, then a secondary "See the sample plan" button.
- **Closing card:** "Check your own household", the Glasgow coverage notice and a second Start, with the `pin` Peek.
- **Figures:** every £ and count comes from `lib/landing-example.ts`, which `lib/landing-example.test.ts` pins to `data/fixtures/jamie-response-full.json`. The page never calculates, ranks or reranks anything.
- **Motion:** only the mascot moves (Peek autoplay, the Guide's 420ms fade-up on a pose change, and its reaction every 9s). All of it stops under reduced motion.

### Sample-data banner (signature)
This is a full-width Tint band above the header on every sample screen. It holds a "SAMPLE DATA" slate tag, a plain sentence naming the made-up household, and a right-aligned "Use my own answers" link in Ink Soft.

## Do's and Don'ts

### Do:
- **Do** use Public-Service Blue for every primary action, link, focus ring, selection and native control, and for nothing else.
- **Do** set money in Ink with tabular figures. The headline £ range is never blue.
- **Do** pair every status colour with words and an icon (Eligible, Conditional, Official rule, Model estimate, SAMPLE DATA).
- **Do** keep Inter at 400/500/600, self-hosted, with the system fallback stack.
- **Do** keep 3px blue focus outlines on every interactive element, with an offset.
- **Do** use 4px for chips, 6px for controls (buttons, inputs, tags, nav rows), 10px for panels, and circles only on equal-sided marks.
- **Do** print the exact estimate notice above every result and copied plan.

### Don't:
- **Don't** reintroduce forest green (#0B6650) or its family (#084A3A, #0A4637, mint tints such as #E3F1EC). The old look is retired.
- **Don't** reintroduce Public Sans, or any weight of 700 or 800. Heavy display type was part of the replaced look.
- **Don't** use pill shapes (999px) on anything with text. Pills are retired; circles stay only on equal-sided marks.
- **Don't** use green-tinted greys (#10201A, #56655F, #D9DFDB, #F3F5F2 and their family). Every neutral comes from the cool ramp above.
- **Don't** add a second accent hue, gradients or decorative colour fields. The old amber accent #F2B04A is no longer an accent: amber means caution only.
- **Don't** use red for money, debt or urgency. Red marks validation errors only.
- **Don't** imply endorsement by Glasgow City Council, BlackRock, GUTS or any awarding body. Do not use their logos, colours, typefaces or lockups. Name them in plain text only, as destinations ("Opens glasgow.gov.uk. Glasgow City Council decides.").
- **Don't** use Mid Rule (#B4B9C1) or lighter as the only visible edge of an interactive control. Control boundaries start at Control Edge.
- **Don't** set body text in Subtle Grey. It is for decorative icons and disabled text only.
- **Don't** use hard, zero-blur offset shadows.

## Known Open Issues

These are defects the build carries. They are not rules. They are outside this round because the prototype layout is pinned. Do not copy them into new surfaces.

- **Eyebrow kickers:** the build has uppercase tracked labels (0.04 to 0.06em, 14 to 15px/600) above headings: "Glasgow City first", "Your plan for this week", "Why this? · Step 1", and the stepper heading "Your answers". They are not a typography role in this system. New screens lead with the heading itself.
- **S2 error, 390px:** the rent and council-tax inputs with "£" prefix overflow the viewport on mobile. This is pre-existing.
- **Mobile header crowding:** at 390px, the location chip and "Start again" wrap under the wordmark, and the header feels cramped below the sample banner.
- **Soft control edges:** the drawer close button (1.5px) and the unselected sample card (2px) use Mid Rule (1.97:1) as their edge. They are identified by their icon and radio respectively, but new controls should not repeat this.

## Demo showcase (18 October 2026)

For the judges’ demo, remove the landing and header location chips and the generic coverage promotion. Show coverage gaps when a selected council is unsupported. Use a concise estimate footnote rather than repeated warning panels. Source verification and evidence strength remain in Figures and their evidence, Why this and Source status. Operational failures and omitted results still show the partial-result state; routine source review status alone does not trigger it. The API keeps its canonical notice and flags. The landing header links to interactive API docs at `/api/docs`.
