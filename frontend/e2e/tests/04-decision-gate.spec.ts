import { test, expect } from '@playwright/test';
import { APIClient } from '../utils/api-client';
import { LoginPage } from '../utils/pages/login.page';
import path from 'path';

test.describe('Decision Gate Testing', () => {
  let apiClient: APIClient;
  const testEmail = `decision-test-${Date.now()}@example.com`;
  const testPassword = 'SecurePass123!';
  const testName = 'Decision Test User';
  const sieveAPKPath = path.join(process.env.HOME || '', 'Downloads', 'sieve.apk');
  let scanId: string;

  test.beforeAll(async () => {
    apiClient = new APIClient('http://localhost:8000');

    // Register and login
    try {
      await apiClient.register(testEmail, testPassword, testName);
    } catch (error) {
      // Ignore if exists
    }

    await apiClient.login(testEmail, testPassword);

    // Upload APK
    const apkResponse = await apiClient.uploadAPK(sieveAPKPath);
    const apkId = apkResponse.data.id;

    // Register device
    const deviceResponse = await apiClient.registerDevice(
      'decision-test-device',
      'Decision Test Device',
      'emulator-5554'
    );
    const deviceId = deviceResponse.data.id;

    // Create scan with 'supervised' autonomy (requires decisions)
    const scanResponse = await apiClient.createScan(apkId, deviceId, 'supervised');
    scanId = scanResponse.data.id;

    // Start scan to generate findings and decisions
    await apiClient.startScan(scanId);
  });

  test.describe('Pending Decisions Display', () => {
    test('should show pending decisions notification', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/dashboard');

      // Wait for scan to generate findings
      await page.waitForTimeout(30000); // Wait 30s for findings

      // Should see notification badge or indicator
      await expect(
        page.locator('[data-testid="pending-decisions"], .notification-badge, text=/pending.*decision/i')
      ).toBeVisible({ timeout: 60000 });
    });

    test('should list pending decisions via API', async () => {
      // Wait for decisions to be created
      await new Promise((resolve) => setTimeout(resolve, 30000));

      const response = await apiClient.getPendingDecisions();

      expect(response.status).toBe(200);
      expect(Array.isArray(response.data)).toBe(true);

      if (response.data.length > 0) {
        expect(response.data[0]).toHaveProperty('id');
        expect(response.data[0]).toHaveProperty('finding_id');
        expect(response.data[0]).toHaveProperty('status', 'pending');
      }
    });

    test('should display decisions list in UI', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/decisions');

      // Should see decisions table
      await expect(
        page.locator('table, [data-testid="decisions-table"]')
      ).toBeVisible({ timeout: 10000 });
    });
  });

  test.describe('Decision Details', () => {
    let decisionId: string;

    test.beforeAll(async () => {
      // Wait and get first pending decision
      await new Promise((resolve) => setTimeout(resolve, 30000));

      const response = await apiClient.getPendingDecisions();
      if (response.data.length > 0) {
        decisionId = response.data[0].id;
      }
    });

    test('should display decision context', async ({ page }) => {
      if (!decisionId) {
        test.skip();
        return;
      }

      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/decisions/${decisionId}`);

      // Should show finding details
      await expect(page.locator('text=/finding/i')).toBeVisible();
      await expect(page.locator('text=/severity/i')).toBeVisible();
    });

    test('should show exploitation details', async ({ page }) => {
      if (!decisionId) {
        test.skip();
        return;
      }

      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/decisions/${decisionId}`);

      // Should show what will be done
      await expect(
        page.locator('text=/proposed.*action|exploit.*details/i')
      ).toBeVisible();
    });

    test('should display risk assessment', async ({ page }) => {
      if (!decisionId) {
        test.skip();
        return;
      }

      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/decisions/${decisionId}`);

      // Should show risk level
      await expect(
        page.locator('text=/risk|impact/i')
      ).toBeVisible();
    });
  });

  test.describe('Decision Actions', () => {
    let decisionId: string;

    test.beforeEach(async () => {
      // Get fresh decision for each test
      const response = await apiClient.getPendingDecisions();
      if (response.data.length > 0) {
        decisionId = response.data[0].id;
      }
    });

    test('should approve decision', async ({ page }) => {
      if (!decisionId) {
        test.skip();
        return;
      }

      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/decisions/${decisionId}`);

      // Click approve
      await page.click('button:has-text("Approve")');

      // Should show confirmation or success
      await expect(
        page.locator('text=/approved|success/i')
      ).toBeVisible({ timeout: 10000 });
    });

    test('should reject decision with reason', async ({ page }) => {
      if (!decisionId) {
        test.skip();
        return;
      }

      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/decisions/${decisionId}`);

      // Click reject
      await page.click('button:has-text("Reject")');

      // Should show reason textarea
      await page.fill('textarea[name="reason"], textarea', 'Too risky for production environment');

      // Submit
      await page.click('button:has-text("Submit"), button:has-text("Confirm")');

      // Should show success
      await expect(
        page.locator('text=/rejected|success/i')
      ).toBeVisible({ timeout: 10000 });
    });

    test('should approve decision via API', async () => {
      if (!decisionId) {
        test.skip();
        return;
      }

      const response = await apiClient.submitDecision(
        decisionId,
        'approve',
        'Automated test approval'
      );

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('status', 'approved');
    });

    test('should reject decision via API', async () => {
      if (!decisionId) {
        test.skip();
        return;
      }

      const response = await apiClient.submitDecision(
        decisionId,
        'reject',
        'Security concerns - automated test'
      );

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('status', 'rejected');
    });
  });

  test.describe('Bulk Decision Actions', () => {
    test('should select multiple decisions', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/decisions');

      // Should have checkboxes
      const checkboxes = page.locator('input[type="checkbox"]');
      const count = await checkboxes.count();

      if (count > 1) {
        // Select first two
        await checkboxes.nth(0).check();
        await checkboxes.nth(1).check();

        // Should show bulk action buttons
        await expect(
          page.locator('button:has-text("Approve Selected"), button:has-text("Reject Selected")')
        ).toBeVisible();
      }
    });

    test('should approve multiple decisions', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/decisions');

      const checkboxes = page.locator('input[type="checkbox"]');
      const count = await checkboxes.count();

      if (count > 1) {
        // Select multiple
        await checkboxes.nth(0).check();
        await checkboxes.nth(1).check();

        // Approve all
        await page.click('button:has-text("Approve Selected")');

        // Confirm
        if (await page.locator('button:has-text("Confirm")').isVisible()) {
          await page.click('button:has-text("Confirm")');
        }

        // Should show success
        await expect(
          page.locator('text=/approved|success/i')
        ).toBeVisible({ timeout: 10000 });
      }
    });

    test('should reject multiple decisions', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/decisions');

      const checkboxes = page.locator('input[type="checkbox"]');
      const count = await checkboxes.count();

      if (count > 1) {
        // Select multiple
        await checkboxes.nth(0).check();
        await checkboxes.nth(1).check();

        // Reject all
        await page.click('button:has-text("Reject Selected")');

        // Enter reason
        await page.fill('textarea', 'Bulk rejection - automated test');

        // Confirm
        await page.click('button:has-text("Submit"), button:has-text("Confirm")');

        // Should show success
        await expect(
          page.locator('text=/rejected|success/i')
        ).toBeVisible({ timeout: 10000 });
      }
    });
  });

  test.describe('Decision History', () => {
    test('should show decision status', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/decisions');

      // Should show status for each decision
      await expect(
        page.locator('text=/pending|approved|rejected/i')
      ).toBeVisible();
    });

    test('should show who made decision', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/decisions');

      // Filter to show approved/rejected only
      const processedDecisions = page.locator('tr:has-text("approved"), tr:has-text("rejected")');

      const count = await processedDecisions.count();
      if (count > 0) {
        // Should show user email or name
        await expect(processedDecisions.first()).toContainText(testEmail);
      }
    });

    test('should show decision timestamp', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/decisions');

      // Should have timestamp column
      await expect(
        page.locator('th:has-text("Time"), th:has-text("Date")')
      ).toBeVisible();
    });
  });
});
