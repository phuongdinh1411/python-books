// Browser smoke tests: run with `npx playwright test` from guide/.
import { test, expect } from '@playwright/test';
import { course } from '../js/manifest.js';

const firstModule = course.tracks.flatMap((t) => t.modules).find((m) => m.status === 'ready');
const firstProblem = course.problemTracks.flatMap((t) => t.problems).find((p) => p.status === 'ready');

async function noHorizontalOverflow(page) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(1);
}

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => localStorage.clear());
});

test('home renders hero, path choice, course map, and visual models', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('.hero h1')).toHaveText(course.title);
  await expect(page.locator('.skip-link')).toHaveAttribute('href', '#content');
  await expect(page.locator('progress[aria-label]')).toHaveCount(1);
  await expect(page.locator('[data-path-choice] a')).toHaveCount(2);
  for (const sel of ['[data-course-map] img', '[data-visual-models] img']) {
    const ok = await page.locator(sel).evaluate((img) => img.complete && img.naturalWidth > 0);
    expect(ok).toBe(true);
  }
  await noHorizontalOverflow(page);
});

test('track tabs work with the keyboard', async ({ page, isMobile }) => {
  test.skip(isMobile, 'keyboard test runs on desktop');
  await page.goto('/');
  const tabs = page.getByRole('tab');
  await tabs.first().focus();
  await page.keyboard.press('ArrowRight');
  await expect(tabs.nth(1)).toHaveAttribute('aria-selected', 'true');
  await expect(tabs.nth(1)).toBeFocused();
  await page.keyboard.press('End');
  await expect(tabs.last()).toHaveAttribute('aria-selected', 'true');
  await expect(page.locator(`#${await tabs.last().getAttribute('aria-controls')}`)).toBeVisible();
});

test('choosing a module card loads the lesson and focuses the reader', async ({ page, isMobile }) => {
  await page.goto('/');
  await page.locator(`[data-card="${firstModule.id}"] a`).click();
  await expect(page.locator('#main-heading')).toHaveText(firstModule.title);
  await expect(page.locator('main.content')).toBeFocused();
  await expect(page).toHaveURL(new RegExp(`module=${firstModule.id}`));
  await expect(page.locator('[data-real-world-anchor]')).toBeVisible();
  if (isMobile) await expect(page.locator('[data-jump-links] a').first()).toBeVisible();
});

test('lesson diagram loads and fits inside its section', async ({ page }) => {
  await page.goto(`/?module=${firstModule.id}`);
  const img = page.locator('[data-lesson-diagram] img');
  await expect(img).toBeVisible();
  expect(await img.evaluate((i) => i.complete && i.naturalWidth > 0)).toBe(true);
  const box = await img.boundingBox();
  const section = await page.locator('[data-lesson-diagram]').boundingBox();
  expect(box.x).toBeGreaterThanOrEqual(section.x - 1);
  expect(box.x + box.width).toBeLessThanOrEqual(section.x + section.width + 1);
  const caption = await page.locator('[data-lesson-diagram] figcaption').boundingBox();
  expect(caption.y).toBeGreaterThanOrEqual(box.y + box.height - 1);
  await noHorizontalOverflow(page);
});

test('quiz answer shows feedback and an explanation', async ({ page }) => {
  await page.goto(`/?module=${firstModule.id}`);
  const quiz = page.locator('.quiz').first();
  await quiz.locator('li[data-correct="false"] input').first().check();
  await expect(quiz.locator('.quiz-feedback')).toHaveClass(/bad/);
  await expect(quiz.locator('.quiz-explain')).toBeVisible();
  await quiz.locator('li[data-correct="true"] input').check();
  await expect(quiz.locator('.quiz-feedback')).toHaveClass(/good/);
});

test('completion button updates state and progress', async ({ page }) => {
  await page.goto(`/?module=${firstModule.id}`);
  const btn = page.locator('[data-complete]');
  await expect(btn).toHaveAttribute('aria-pressed', 'false');
  await btn.click();
  await expect(btn).toHaveAttribute('aria-pressed', 'true');
  await expect(btn).toHaveText('Lesson complete');
  await expect(page.locator('[data-progress-text]')).toContainText('1 of');
});

test('lab rejects invalid input and computes valid input', async ({ page }) => {
  await page.goto('/?view=labs');
  const lab = page.locator('.lab-card').first();
  for (const t of ['Scenario', 'Try this', 'What the result means', 'Try next', 'Reflect', 'On the job']) {
    await expect(lab.locator('.lab-section-title', { hasText: t })).toHaveCount(1);
  }
  const input = lab.locator('input').first();
  await input.fill('');
  await lab.locator('button[type="submit"]').click();
  await expect(input).toHaveAttribute('aria-invalid', 'true');
  await expect(lab.locator('[data-lab-error]')).toBeVisible();
  await input.fill('2');
  await lab.locator('button[type="submit"]').click();
  await expect(input).toHaveAttribute('aria-invalid', 'false');
  await expect(lab.locator('[data-lab-output]')).toContainText(/\d/);
});

test('problem ladder renders and a prompt gives feedback only after an answer', async ({ page }) => {
  await page.goto('/?view=problems');
  await expect(page.locator('[data-problem-ladder]')).toBeVisible();
  const card = page.locator(`[data-problem-card="${firstProblem.id}"]`);
  await expect(card.locator('.status-badge.difficulty')).toBeVisible();
  await expect(card.locator('dt', { hasText: 'Before you start' })).toBeVisible();
  await card.locator('a').click();
  await expect(page.locator('#main-heading')).toHaveText(firstProblem.title);
  const prompt = page.locator('[data-prompt="prediction"]');
  const feedback = prompt.locator('[data-problem-feedback]');
  await expect(feedback).toBeHidden();
  await prompt.locator('[data-check-prompt]').click();
  await expect(prompt.locator('textarea')).toHaveAttribute('aria-invalid', 'true');
  await expect(feedback).toBeHidden();
  await prompt.locator('textarea').fill('The exchange filled me from cheaper sellers first.');
  await prompt.locator('[data-check-prompt]').click();
  await expect(feedback).toBeVisible();
});

test('patterns page shows cards and a drill gives two-sided feedback', async ({ page }) => {
  await page.goto('/?view=patterns');
  const card = page.locator('.pattern-card').first();
  await expect(card.locator('.cue')).toBeVisible();
  await expect(card.locator('.pattern-steps li').first()).toBeVisible();
  await expect(card.locator('.expert-trace')).toBeVisible();
  await expect(card.locator('.misleads')).toBeVisible();
  const drill = page.locator('[data-pattern-drill]').first();
  await expect(drill.locator('[data-drill-feedback="best"]')).toBeHidden();
  await drill.locator('li[data-best="false"] input').first().check();
  await expect(drill.locator('[data-drill-feedback="best"]')).toBeVisible();
  await expect(drill.locator('[data-drill-feedback="tempting"]')).toBeVisible();
  await noHorizontalOverflow(page);
});

test('a module that uses a pattern links to the playbook', async ({ page }) => {
  await page.goto(`/?module=${firstModule.id}`);
  await expect(page.locator('#s-reason [data-move] a')).toHaveAttribute('href', /view=patterns/);
});

test('mobile outline drawer opens and closes', async ({ page, isMobile }) => {
  test.skip(!isMobile, 'drawer only on small screens');
  await page.goto('/');
  const toggle = page.locator('[data-sidebar-toggle]');
  await toggle.click();
  await expect(toggle).toHaveAttribute('aria-expanded', 'true');
  await expect(page.locator('.course-sidebar')).toHaveClass(/is-open/);
  await page.locator('[data-sidebar-scrim]').click({ position: { x: 350, y: 300 } });
  await expect(toggle).toHaveAttribute('aria-expanded', 'false');
});
