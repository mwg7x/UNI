---
name: UNI Movie Recommender
description: Cinematic discovery through real film artwork and conversational recommendations.
colors:
  canvas: "#0c0d10"
  surface: "#181a20"
  text: "#f5f5f7"
  muted: "#adb0bc"
  brand-red: "#f13445"
  action-red: "#d52235"
  action-hover: "#c21c2e"
  secondary: "#23252d"
  secondary-hover: "#30333e"
  field: "#191b21"
  field-border: "#343640"
  rail-neutral: "#15161b"
  selected: "#f3f3f5"
  selected-text: "#16171c"
  rating: "#f2d68a"
  focus: "#fff"
typography:
  display:
    fontFamily: "Barlow, sans-serif"
    fontSize: "clamp(3.8rem, 6vw, 6rem)"
    fontWeight: 700
    lineHeight: 0.96
    letterSpacing: "-.025em"
  headline:
    fontFamily: "Barlow, sans-serif"
    fontSize: "clamp(2.6rem, 4.5vw, 4rem)"
    fontWeight: 700
    lineHeight: 1.08
    letterSpacing: "-.02em"
  body:
    fontFamily: "Segoe UI, sans-serif"
    fontSize: ".96rem"
    lineHeight: 1.65
  title:
    fontFamily: "Segoe UI, sans-serif"
    fontSize: ".87rem"
    fontWeight: 600
    lineHeight: 1.3
  label:
    fontFamily: "Segoe UI, sans-serif"
    fontSize: ".8rem"
rounded:
  action: "5px"
  poster-field: "7px"
  request: "8px"
  pill: "99px"
spacing:
  compact: ".6rem"
  standard: "1rem"
  comfortable: "1.5rem"
  section: "2rem"
components:
  button-primary:
    backgroundColor: "{colors.action-red}"
    textColor: "{colors.focus}"
  button-primary-hover:
    backgroundColor: "{colors.action-hover}"
  button-secondary:
    backgroundColor: "{colors.secondary}"
    textColor: "{colors.text}"
  button-secondary-hover:
    backgroundColor: "{colors.secondary-hover}"
  search-field:
    backgroundColor: "{colors.field}"
    textColor: "{colors.text}"
    rounded: "{rounded.poster-field}"
  genre-pill:
    backgroundColor: "{colors.rail-neutral}"
    rounded: "{rounded.pill}"
  genre-pill-selected:
    backgroundColor: "{colors.selected}"
    textColor: "{colors.selected-text}"
    rounded: "{rounded.pill}"
---

# Design System: UNI Movie Recommender

## Overview

**Creative North Star: "Cinematic movie discovery"**

UNI uses a cinematic, poster-led presentation: near-black ground, red branding, real film artwork and compact controls. Condensed titles give films scale while quiet body typography keeps facts and actions legible.

The confirmed Netflix-inspired visual reference informs density and imagery without implying affiliation. UNI remains a discovery and recommendation product; controls describe finding, inspecting and saving films.

**Key Characteristics:**

- Real film artwork carries visual interest.
- Condensed display type contrasts with quiet interface text.
- Dark tonal layers and restrained borders organize dense rows.
- Red actions and white focus outlines remain distinct from artwork.

## Colors

Warm red identity and action colors sit on cool near-black neutrals; artwork supplies the wider palette. Frontmatter values are normative and mirror `cinema.css` and the Streamlit theme.

### Primary

- **Brand red:** UNI lettering, active navigation underline and caret accents.
- **Action red / action hover:** primary button fills. The reviewed white-text primary button contrast is 5.11:1.

### Neutral

- **Canvas / surface:** page ground and Streamlit secondary surface.
- **Text / muted:** reading text and secondary explanations.
- **Secondary / secondary hover:** solid secondary actions.
- **Field / field border:** search control background and outline.
- **Rail neutral / selected / selected text:** genre controls and their inverted selected state.
- **Focus:** white keyboard outlines and primary action lettering.
- **Rating:** warm pale-gold IMDb facts; this is a metadata accent, not a second action color.

**The Artwork First Rule.** Use real, film-specific poster and backdrop artwork, with readable text fallbacks when artwork is unavailable.

**The Action Red Rule.** Keep the vivid brand red for identity; use the deeper primary-action red for white button text.

## Typography

**Display Font:** local Barlow Condensed Bold, registered as `Barlow`, with sans-serif fallback.
**Body Font:** Segoe UI, with sans-serif fallback.

**Character:** large condensed film titles provide cinematic compression; modest interface text supports dense browsing. The local font file is `src/ui/static/BarlowCondensed-Bold.ttf`.

### Hierarchy

- **Display:** uppercase hero film title using the frontmatter display role; tablet and mobile overrides are 4.5rem and 3.6rem.
- **Headline:** page-level title; mobile uses 2.6rem.
- **Section heading:** Segoe UI, typically 1.27rem with 1.4 line height; mobile uses 1.12rem. General headings use weight 650.
- **Title:** single-line poster title with ellipsis.
- **Body:** hero synopsis uses the body role and a 480px maximum width; mobile uses .84rem.
- **Label:** compact controls; poster metadata uses .72rem and 1.8 line height.

**The Condensed Title Rule.** Use the local Barlow Condensed face for the brand and major film/page titles; use Segoe UI for controls, facts and reading text.

## Layout

The centered page has a 1600px maximum width and desktop padding of 1.3rem 3.5rem 2rem. The global vertical stack uses a 1.2rem gap. At 900px and below, side gutters become 1.5rem; at 640px and below, they become 1rem.

Navigation combines brand, three destinations, search and a profile marker. Mobile wraps search beneath the navigation and hides the profile marker. Hero copy stays left over a full-width backdrop, with a pair of actions below. The desktop hero is at least 430px high, 480px above 1500px; narrow screens use 400px.

Movie rows have six columns on desktop. Search, saved films and chat results batch into rows of six. On mobile, every row scrolls independently with 145px columns, a 12px gap and mandatory horizontal scroll snapping. Poster imagery stays at 2:3. Empty rows become explanatory text rather than blank poster placeholders.

**The Contained Rail Rule.** On narrow screens, horizontal scrolling belongs inside movie rows; the surrounding page stays within the viewport.

## Elevation & Depth

Depth comes from tonal surfaces and artwork gradients rather than card shadows. The hero layers a dark left-to-right gradient and a bottom fade into the canvas; synopsis text has a subtle dark shadow for legibility. Poster hover raises the tile by 5px over 220ms with `cubic-bezier(.2,.8,.2,1)`. Reduced-motion preference removes transitions and animations.

## Shapes

The hero is square-cornered and edge-to-edge within the content container. Portrait art and search fields share gently curved corners; compact hero actions are tighter. Genre filters are pills. User request bubbles are softly rectangular. Borders are quiet separators and field/action affordances rather than decorative frames.

## Components

### Buttons

Primary actions use the deeper red and white text, with weight 600. Secondary actions use the neutral action surface and a lighter border on hover. Hero actions have compact corners, at least 43px height and .85rem text (.75rem on mobile). Retain the native Streamlit button semantics. Keyboard focus uses a white 2px outline, offset by 4px; poster buttons use a 3px offset.

### Chips

Genre pills use a dark fill, thin neutral border, .35rem 1rem padding and compact text. Selection inverts to a light fill and dark text. Do not rely solely on red for selected genre state.

### Cards / Containers

Poster tiles are image-first and have no enclosing panel. Titles and factual metadata sit below the image. The whole tile is a semantic button with an accessible film title. A saved-state badge may overlay the poster. Artwork fallback says “Artwork unavailable.” The recommendation banner uses a quiet dark surface and modest rounding; chat requests use their own neutral bubble.

### Inputs / Fields

Search uses a dark field, subtle border and rounded corners with muted placeholder text. Chat input uses a slightly lighter tonal surface and a stronger neutral border. Both retain native text entry and the global visible focus treatment. Request errors keep the conversation and invite a retry.

### Navigation

The three destinations use understated text, becoming white with a red underline when selected. The brand is condensed red type. Search remains available on mobile beneath the navigation; the profile marker is decorative and has no account behavior.

### Film Feature

Use a film-specific backdrop, condensed title, IMDb/year/runtime facts, genres, a verified synopsis or honest fallback, and “Find similar” with an inspect/save secondary action. The mobile view retains both actions. Avoid placing bright artwork under reading text without the existing gradient protection.

### Saved List and Conversation

Saved films reuse poster rows and clearly state local-computer persistence. Empty-list copy directs viewers to open a film and add it. Recommendation chat begins with concise sample requests, then combines plain-language answers and the same poster tiles. Its preferences remain temporary session state.

## Do's and Don'ts

### Do:

- **Do** preserve visible keyboard focus and reduced-motion support.
- **Do** keep portrait posters at a consistent 2:3 ratio and retain their title and factual metadata.
- **Do** use verified film artwork and metadata, preserving TMDb attribution and source receipts.
- **Do** describe My list as saved on this computer; chat preferences are temporary session state.

### Don't:

- **Don’t** use vivid brand red as the white-text primary button fill.
- **Don’t** imply streaming, Netflix affiliation, invented match percentages or unsupported film facts.
- **Don’t** make the whole mobile page horizontally scrollable.
- **Don’t** promote small badge lettering or the profile initial into a general display typography system.

Artwork provenance remains with the per-film TMDb source receipts in the ignored cache; retain visible TMDb attribution. No generated composition or external quality-bar card exists for this build. Small uppercase badge lettering and the decorative profile initial are implementation details, not reusable display patterns.
