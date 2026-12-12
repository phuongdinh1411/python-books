# Tests

- `static-check.js` reads `PROFILE.md`, the generated content, and the data files, and fails on any broken quality gate: course size, required sections, unique diagrams and examples, quiz shape and answer-length cues, practice ladder, rubrics, writing voice, reading level, problem-first rules, and the pattern playbook. `--strict` also fails while any lesson is still in preparation.
- `smoke.spec.js` drives the guide in Chromium on a desktop and a phone viewport: home page, tabs, a module, a problem, quizzes, prompts, labs, drills, completion, and diagram placement.

Run both with `npm test` from `guide/`.
