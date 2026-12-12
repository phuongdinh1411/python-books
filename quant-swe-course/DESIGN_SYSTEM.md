# Design system

The guide should feel like a workbench for long study sessions: a quiet outline on the left, one lesson at a time in a readable column, and practice tools that respond clearly.

## Tokens

All components use semantic aliases defined in `guide/css/styles.css`. Change the palette by editing the `--palette-*` values, not the components.

| Token | Value | Use |
|---|---|---|
| `--color-bg` | paper `#f7f8f6` | Page background |
| `--color-surface` | white | Cards, reader panels |
| `--color-surface-muted` | `#eef2f1` | Inline code, table headers, lab output |
| `--color-text` | ink `#13212e` | Body text |
| `--color-muted` | `#4a5a6a` | Secondary text, captions |
| `--color-border` | `#d5dddc` | Card and table borders |
| `--color-brand` | teal `#0d5c63` | Links, primary buttons, active tab |
| `--color-brand-strong` | `#08434a` | Hover, headings on brand-soft backgrounds |
| `--color-brand-soft` | `#e2f1f1` | Active outline item, teach-back panel |
| `--color-accent` | amber `#d98a1f` | Lab and drill borders, hero rule. Never small text. |
| `--color-accent-text` | `#8a5108` | Text-safe accent for eyebrows and boundary notes |
| `--color-focus` | `#2563eb` | Focus outline |
| `--color-success` / `--color-warning` / `--color-danger` | green, amber, red | Quiz feedback, invalid inputs, trap callouts |
| `--space-1` to `--space-7` | 4, 8, 12, 16, 24, 32, 48 px | All spacing |
| `--radius-1`, `--radius-2` | 6 px, 12 px | Controls, cards |
| `--shadow-1`, `--shadow-2` | light, raised | Resting cards, current card |
| `--measure` | 72ch | Maximum line length for prose |
| `--target-min` | 44 px | Minimum height of anything clickable |

Teal reads as calm and technical, and amber marks the places where you do something (labs, drills). The accent never carries small text; `--color-accent-text` does.

## Components

| Component | Where | Rules |
|---|---|---|
| CourseHeader | `.topbar` | Sticky, brand mark, section links, progress pill, outline toggle on mobile |
| CourseOutline | `.course-sidebar` | Problems, then concept tracks, then reference pages. Current item uses `aria-current`; completed items show a check; unwritten items are muted |
| MobileCourseNav | `.sidebar-toggle`, `.jump-links` | Below 900 px the outline becomes a drawer, and each lesson shows sticky jump links to its sections |
| Hero | `.hero` | Title, promise, guiding question, and the problems-or-concepts choice. Nothing else |
| CourseMap / VisualModels | `.course-map`, `.visual-models` | Two engine-built SVGs on the home page |
| TrackTabs | `[role=tablist]` | Arrow keys, Home, and End move between tabs |
| ModuleCard / ProblemLadder | `.module-card`, `.problem-card` | Status badge, title, one-line outcome, concepts or learner need |
| ReaderSection | `.reader` | Prose capped at `--measure`; focus moves here after a card is chosen |
| LessonDiagram | `.lesson-diagram` | Full reader width, prose stacked under it, never a side column |
| LearningPanel | `.first-principles-grid`, `.teach-back` | Six cards, each a bold lead plus two short bullets |
| RealWorldAnchor | `.real-world-anchor` | A work scene plus a boundary note in the accent text colour |
| Callout | `.callout`, `.misconception` | Used for the common trap |
| ToolCard | `.quiz`, `.lab-card` | Radio plus text rows; feedback near the control; explanation always shown after an answer |
| ProblemPrompt | `.prompt` | A text area; feedback stays hidden until you write something |
| PatternCard / PatternDrill | `.pattern-card`, `.pattern-drill` | Card shows name, formal term, cue, steps, trace, misleads note, contrast. Drill feedback appears after a choice |
| GlossaryPanel | `.glossary-list` | Term, definition, link to the lesson |
| StatusBadge | `.status-badge` | Open, Done, In preparation, difficulty |

## Interaction and accessibility rules

- A skip link jumps to the lesson. Every focusable element has a visible `:focus-visible` outline.
- The progress bar has an accessible label and a text summary beside it.
- Lab inputs that are empty or out of range get `aria-invalid="true"` and an error message next to the output.
- The completion button changes its text and its `aria-pressed` state.
- Problem prompts reject an empty answer with a visible hint before showing feedback.
- Tables and code blocks scroll inside their own container, so the page never scrolls sideways on a phone.
- Motion is limited to the drawer slide and is turned off under `prefers-reduced-motion`.
