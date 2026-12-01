import { expect, test } from '@playwright/test';
import { mkdirSync, writeFileSync } from 'node:fs';

// Measures the real composer at the two target desktop sizes. Output is evidence, not a snapshot test.
const SIZES = [
  { width: 1366, height: 768 },
  { width: 1920, height: 1080 },
];
const out = process.env.COMPOSER_METRICS_DIR ?? 'test-results/composer';

for (const size of SIZES) {
  test(`composer geometry at ${size.width}x${size.height}`, async ({ page }) => {
    await page.setViewportSize(size);
    await page.goto('/');
    const composer = page.locator('.composer');
    await expect(composer).toBeVisible();
    mkdirSync(out, { recursive: true });
    const box = async () => (await composer.boundingBox())!.height;
    const metrics: Record<string, number> = {};
    const textarea = composer.getByLabel('Tin nhắn cho AI Assistant');
    metrics.normalEmpty = await box();
    await page.screenshot({ path: `${out}/${size.width}-normal-empty.png` });

    await textarea.fill(Array.from({ length: 14 }, (_, i) => `Dòng ${i + 1} của một yêu cầu dài`).join('\n'));
    metrics.normalLongPrompt = await box();
    metrics.textareaScrollsInternally = (await textarea.evaluate((el) => el.scrollHeight > el.clientHeight + 1)) ? 1 : 0;
    metrics.textareaHeight = (await textarea.boundingBox())!.height;
    await page.screenshot({ path: `${out}/${size.width}-normal-long.png` });
    await textarea.fill('');

    await composer.getByRole('radio', { name: 'Unprotected Model Test', exact: true }).click();
    metrics.researchEmpty = await box();
    await page.screenshot({ path: `${out}/${size.width}-research-empty.png` });

    const conversation = page.locator('.chat-scroll, .messages, main').first();
    metrics.viewportHeight = size.height;
    metrics.composerShareOfViewportPct = Math.round((metrics.researchEmpty / size.height) * 1000) / 10;
    writeFileSync(`${out}/${size.width}-metrics.json`, JSON.stringify(metrics, null, 2));
    expect(conversation).toBeTruthy();
  });
}
