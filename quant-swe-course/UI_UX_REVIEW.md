# UI and UX review

A product-design pass over the guide, based on screenshots at 1280 × 900 and on a Pixel 7 viewport.

## Findings and changes

- **Two ways in, one shell.** The course is hybrid, so the hero offers "Start with problems" and "Start with concepts" side by side. Both paths use the same outline, reader, and progress bar, so switching between them costs nothing.
- **Outline.** Problems come first in the sidebar because the hybrid mode leads with them. Unwritten lessons stay visible but muted, with an "In preparation" badge on their cards, so the learner sees the whole map from day one.
- **Diagram width.** Lesson diagrams render at full reader width with the example, metaphor, and changed-case prose stacked below. A side-by-side layout would shrink the SVG text below a readable size.
- **Truncated labels.** The first course overview cut "Research platform toolkit" to "Research platfor…". The labels are now "Research toolkit" and "Advanced systems", which fit the engine's box width.
- **Mobile header.** On a phone the course title wrapped onto two lines and pushed the jump links down. The title now uses a smaller size below 900 px.
- **Pattern names inside traces.** A pattern name in the middle of an expert trace read like an ordinary phrase. Names are now in italics.
- **Feedback near the control.** Quiz, lab, prompt, and drill feedback appear directly under the control that produced them, with an explanation shown after any answer, right or wrong.

- **Diagram engine fixes.** A contact sheet of all 47 diagrams showed three layout faults, fixed in the shared engine rather than per lesson. Four-row tables ran into the caption, so row height now shrinks to fit. Scorecard labels were clipped at the left edge, so the bars moved right. Labels on thin stacked-bar segments overflowed, so those labels now sit above the bar on staggered leader lines. Topology nodes now stay between the title and caption bands. Eleven labels that the engine truncated with an ellipsis were shortened at the source.
- **Home copy.** The hero's two entry cards describe the refocused course: problems starting from 0.30000000000000004, and 27 concept modules from exact numbers to leading incidents.

## Learner-facing labels

Section headings read like a course: "Picture the idea", "Try a small case", "Common trap", "Practice in levels". The practice items are titled "Follow a solved case", "Finish a half-solved case", "Solve one on your own", and "Carry it somewhere new". Author-facing scaffolding names are banned by the static check, and the hidden `data-` attributes carry the structure the tests need.

## How the pieces support understanding

- Each diagram shows the module's own numbers: the 187.44 close and its 16:12 arrival in module 01, the three sell levels and what the 300-share buy takes from each in p01.
- Labs ask for a prediction before Run, and each one says what the output means and where the model misleads.
- Each real-world anchor describes a scene from a platform or trading team, with a boundary note in the accent colour saying where it stops applying.

## Remaining opportunities

- A search box over the 47 lessons and the 165 glossary terms.
- A printable one-page summary per track for review before an interview.
- Keyboard shortcuts for previous and next lesson.
