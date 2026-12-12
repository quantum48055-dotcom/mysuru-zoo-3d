// Headless Chromium (software WebGL) probe of the viewer. Called by eval/run_eval.py.
// Usage: node eval/capture.mjs <url> <outdir> <n_cameras>
// Prints one JSON line: {ok, console_errors[], metrics, screenshots[]}
import { chromium } from 'playwright';

const [url, outdir, nCams] = process.argv.slice(2);
const result = { ok: false, console_errors: [], metrics: null, screenshots: [] };
const browser = await chromium.launch({
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
try {
  const page = await browser.newPage({ viewport: { width: 640, height: 360 } });
  page.on('console', (m) => { if (m.type() === 'error') result.console_errors.push(m.text()); });
  page.on('pageerror', (e) => result.console_errors.push(String(e)));
  page.on('requestfailed', (r) => result.console_errors.push(`requestfailed ${r.url()}`));
  await page.goto(url, { waitUntil: 'load', timeout: 60000 });
  await page.waitForFunction(() => window.__metrics && window.__metrics.ready, null, { timeout: 60000 });
  for (let i = 0; i < Number(nCams); i++) {
    await page.evaluate((k) => window.__setEvalCamera(k), i);
    await page.waitForTimeout(500);
    const file = `${outdir}/web_cam${i + 1}.png`;
    await page.screenshot({ path: file });
    result.screenshots.push(file);
  }
  result.metrics = await page.evaluate(() => ({ ...window.__metrics, ...window.__sceneStats() }));
  result.ok = true;
} catch (e) {
  result.console_errors.push(`capture: ${e.message}`);
} finally {
  await browser.close();
}
console.log(JSON.stringify(result));
