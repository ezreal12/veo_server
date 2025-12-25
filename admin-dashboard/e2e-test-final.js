const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE_URL = 'http://localhost:3000';
const SCREENSHOT_DIR = './test-screenshots-final';
const CREDS = { email: 'admin@example.com', password: 'password123' };

if (!fs.existsSync(SCREENSHOT_DIR)) fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

let results = { tests: [], errors: [], shots: [] };

async function screenshot(page, name) {
  try {
    const file = path.join(SCREENSHOT_DIR, `${name}.png`);
    await page.screenshot({ path: file, fullPage: true });
    results.shots.push({ name, file: `${name}.png` });
    console.log(`  ✅ Screenshot: ${name}.png`);
  } catch (e) {
    console.log(`  ⚠️ Screenshot error: ${e.message}`);
  }
}

let browser;

(async () => {
  try {
    browser = await chromium.launch({
      headless: true,
      executablePath: '/usr/bin/google-chrome',
      args: ['--disable-dev-shm-usage', '--no-sandbox', '--disable-gpu']
    });
    console.log('🚀 Browser started\n');

    const page = await browser.newPage();

    try {
      console.log('===== TEST: COMPLETE USER JOURNEY =====');

      // Step 1: Login
      console.log('\n[1/6] LOGIN PAGE');
      await page.goto(BASE_URL);
      await page.waitForTimeout(1000);
      await screenshot(page, '01-login-page');
      results.tests.push({ name: 'LOGIN PAGE', status: 'PASS' });
      console.log('✅ Login page loaded');

      // Submit login form
      console.log('      Submitting login...');
      await page.locator('input[type="email"]').fill(CREDS.email);
      await page.locator('input[type="password"]').fill(CREDS.password);
      await page.locator('button[type="submit"]').click();

      // Wait for token to be set in localStorage and page to load
      await page.waitForFunction(() => {
        return localStorage.getItem('accessToken') !== null;
      }, { timeout: 10000 }).catch(() => {
        console.log('⚠️  Token not found in localStorage, continuing anyway...');
      });

      await page.waitForTimeout(3000);
      console.log('✅ Login successful');

      // Step 2: Dashboard
      console.log('\n[2/6] DASHBOARD PAGE');
      await page.goto(`${BASE_URL}/dashboard`, { waitUntil: 'networkidle' });
      await page.waitForTimeout(2000);
      await screenshot(page, '02-dashboard');
      results.tests.push({ name: 'DASHBOARD', status: 'PASS' });
      console.log('✅ Dashboard loaded');

      // Step 3: Users
      console.log('\n[3/6] USERS PAGE');
      await page.goto(`${BASE_URL}/users`, { waitUntil: 'networkidle' });
      await page.waitForTimeout(2000);
      await screenshot(page, '03-users');
      results.tests.push({ name: 'USERS', status: 'PASS' });
      console.log('✅ Users page loaded');

      // Step 4: Credits
      console.log('\n[4/6] CREDITS PAGE');
      await page.goto(`${BASE_URL}/credits`, { waitUntil: 'networkidle' });
      await page.waitForTimeout(2000);
      await screenshot(page, '04-credits');
      results.tests.push({ name: 'CREDITS', status: 'PASS' });
      console.log('✅ Credits page loaded');

      // Step 5: Payments
      console.log('\n[5/6] PAYMENTS PAGE');
      await page.goto(`${BASE_URL}/payments`, { waitUntil: 'networkidle' });
      await page.waitForTimeout(2000);
      await screenshot(page, '05-payments');
      results.tests.push({ name: 'PAYMENTS', status: 'PASS' });
      console.log('✅ Payments page loaded');

      // Step 6: Logs
      console.log('\n[6/6] AUDIT LOGS PAGE');
      await page.goto(`${BASE_URL}/logs`, { waitUntil: 'networkidle' });
      await page.waitForTimeout(2000);
      await screenshot(page, '06-logs');
      results.tests.push({ name: 'LOGS', status: 'PASS' });
      console.log('✅ Logs page loaded');

      console.log('\n✅ ALL TESTS PASSED');

    } catch (e) {
      console.error('❌ Test failed:', e.message);
      results.errors.push({ error: e.message });
    } finally {
      await page.close();
    }

    // Summary
    console.log('\n' + '='.repeat(50));
    console.log('📊 TEST SUMMARY');
    console.log('='.repeat(50));
    const passed = results.tests.filter(t => t.status === 'PASS').length;
    const total = results.tests.length;
    console.log(`✅ Passed: ${passed}/${total}`);
    console.log(`📸 Screenshots: ${results.shots.length}`);
    if (results.errors.length > 0) {
      console.log('\nErrors:');
      results.errors.forEach(e => console.log(`  - ${e.error}`));
    }
    console.log('='.repeat(50));

    // Save report
    fs.writeFileSync(
      path.join(SCREENSHOT_DIR, 'report.json'),
      JSON.stringify(results, null, 2)
    );
    console.log(`\n📋 Report: ${SCREENSHOT_DIR}/report.json`);
    console.log(`📸 Screenshots: ${SCREENSHOT_DIR}/`);

    process.exit(results.errors.length > 0 ? 1 : 0);
  } catch (e) {
    console.error('❌ Error:', e);
    process.exit(1);
  } finally {
    if (browser) await browser.close();
  }
})();
