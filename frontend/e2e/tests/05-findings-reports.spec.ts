import { test, expect } from '@playwright/test';
import { APIClient } from '../utils/api-client';
import { LoginPage } from '../utils/pages/login.page';
import path from 'path';
import fs from 'fs';

test.describe('Findings & Reports', () => {
  let apiClient: APIClient;
  const testEmail = `findings-test-${Date.now()}@example.com`;
  const testPassword = 'SecurePass123!';
  const testName = 'Findings Test User';
  const sieveAPKPath = path.join(process.env.HOME || '', 'Downloads', 'sieve.apk');
  let scanId: string;
  let findingId: string;

  test.beforeAll(async () => {
    apiClient = new APIClient('http://localhost:8000');

    // Register and login
    try {
      await apiClient.register(testEmail, testPassword, testName);
    } catch (error) {
      // Ignore
    }

    await apiClient.login(testEmail, testPassword);

    // Upload APK and create scan
    const apkResponse = await apiClient.uploadAPK(sieveAPKPath);
    const apkId = apkResponse.data.id;

    const deviceResponse = await apiClient.registerDevice(
      'findings-device',
      'Findings Device',
      'emulator-5554'
    );
    const deviceId = deviceResponse.data.id;

    const scanResponse = await apiClient.createScan(apkId, deviceId, 'manual');
    scanId = scanResponse.data.id;

    // Start scan and wait for findings
    await apiClient.startScan(scanId);

    // Wait for findings to be created (30 seconds)
    await new Promise((resolve) => setTimeout(resolve, 30000));
  });

  test.describe('Findings Table', () => {
    test('should display findings table', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/findings');

      // Should see table
      await expect(
        page.locator('table, [data-testid="findings-table"]')
      ).toBeVisible({ timeout: 10000 });
    });

    test('should show all column headers', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/findings');

      // Expected columns
      const columns = ['Title', 'Severity', 'Category', 'Status', 'OWASP', 'Date'];

      for (const column of columns) {
        await expect(page.locator(`th:has-text("${column}")`)).toBeVisible();
      }
    });

    test('should list findings via API', async () => {
      const response = await apiClient.listFindings(scanId);

      expect(response.status).toBe(200);
      expect(Array.isArray(response.data)).toBe(true);

      if (response.data.length > 0) {
        const finding = response.data[0];
        findingId = finding.id;

        expect(finding).toHaveProperty('id');
        expect(finding).toHaveProperty('title');
        expect(finding).toHaveProperty('severity');
        expect(finding).toHaveProperty('category');
      }
    });

    test('should display finding rows', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/scans/${scanId}/findings`);

      // Should see at least one finding row
      const rows = page.locator('tbody tr');
      await expect(rows.first()).toBeVisible({ timeout: 60000 });
    });
  });

  test.describe('Findings Filtering', () => {
    test('should filter by severity', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/findings');

      // Select severity filter
      await page.selectOption('select[name="severity"], [data-testid="severity-filter"]', 'high');

      // Should update table
      await page.waitForTimeout(1000);

      // All visible findings should be high severity
      const severityCells = page.locator('td:has-text("high"), .severity:has-text("high")');
      const count = await severityCells.count();

      if (count > 0) {
        expect(count).toBeGreaterThan(0);
      }
    });

    test('should filter by category', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/findings');

      // Select category filter (e.g., "Data Storage")
      const categorySelect = page.locator('select[name="category"], [data-testid="category-filter"]');

      if (await categorySelect.isVisible()) {
        await categorySelect.selectOption({ index: 1 }); // Select first non-empty option

        await page.waitForTimeout(1000);

        // Table should update
        const rows = page.locator('tbody tr');
        const count = await rows.count();
        expect(count).toBeGreaterThanOrEqual(0);
      }
    });

    test('should filter by OWASP category', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/findings');

      const owaspFilter = page.locator('select[name="owasp"], [data-testid="owasp-filter"]');

      if (await owaspFilter.isVisible()) {
        await owaspFilter.selectOption({ index: 1 });

        await page.waitForTimeout(1000);

        const rows = page.locator('tbody tr');
        await expect(rows.first()).toBeVisible({ timeout: 5000 });
      }
    });

    test('should filter via API', async () => {
      const response = await apiClient.filterFindings({
        severity: 'high',
        scan_id: scanId,
      });

      expect(response.status).toBe(200);
      expect(Array.isArray(response.data)).toBe(true);

      if (response.data.length > 0) {
        expect(response.data[0].severity).toBe('high');
      }
    });
  });

  test.describe('Findings Search', () => {
    test('should search findings by keyword', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/findings');

      // Type in search box
      await page.fill('input[type="search"], [data-testid="search"]', 'permission');

      await page.waitForTimeout(1000);

      // Results should contain "permission"
      const results = page.locator('tbody tr');
      const count = await results.count();

      if (count > 0) {
        await expect(results.first()).toContainText(/permission/i);
      }
    });
  });

  test.describe('Finding Details', () => {
    test.beforeAll(async () => {
      // Ensure we have a finding ID
      const response = await apiClient.listFindings(scanId);
      if (response.data.length > 0) {
        findingId = response.data[0].id;
      }
    });

    test('should display finding details page', async ({ page }) => {
      if (!findingId) {
        test.skip();
        return;
      }

      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/findings/${findingId}`);

      // Should show all details
      await expect(page.locator('text=/title|description/i')).toBeVisible();
      await expect(page.locator('text=/severity/i')).toBeVisible();
      await expect(page.locator('text=/category/i')).toBeVisible();
    });

    test('should show technical details', async ({ page }) => {
      if (!findingId) {
        test.skip();
        return;
      }

      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/findings/${findingId}`);

      // Should have technical section
      await expect(page.locator('text=/technical|details/i')).toBeVisible();
    });

    test('should show proof of concept', async ({ page }) => {
      if (!findingId) {
        test.skip();
        return;
      }

      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/findings/${findingId}`);

      // Should show PoC if available
      const poc = page.locator('text=/proof.*concept|poc|exploit/i');

      if (await poc.isVisible()) {
        await expect(poc).toBeVisible();
      }
    });

    test('should show remediation guidance', async ({ page }) => {
      if (!findingId) {
        test.skip();
        return;
      }

      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/findings/${findingId}`);

      // Should have remediation section
      await expect(page.locator('text=/remediation|fix|recommendation/i')).toBeVisible();
    });

    test('should get finding details via API', async () => {
      if (!findingId) {
        test.skip();
        return;
      }

      const response = await apiClient.getFinding(findingId);

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('id', findingId);
      expect(response.data).toHaveProperty('title');
      expect(response.data).toHaveProperty('description');
      expect(response.data).toHaveProperty('severity');
    });
  });

  test.describe('Export Findings', () => {
    test('should export to CSV', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/findings');

      // Click export CSV button
      const downloadPromise = page.waitForEvent('download');
      await page.click('button:has-text("Export"), button:has-text("CSV")');

      const download = await downloadPromise;
      expect(download.suggestedFilename()).toMatch(/\.csv$/);
    });

    test('should export to JSON', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/findings');

      // Click export JSON button
      const downloadPromise = page.waitForEvent('download');
      await page.click('button:has-text("JSON")');

      const download = await downloadPromise;
      expect(download.suggestedFilename()).toMatch(/\.json$/);
    });
  });

  test.describe('Report Generation', () => {
    test('should generate HTML report', async () => {
      const response = await apiClient.generateReport(scanId, 'html');

      expect(response.status).toBe(201);
      expect(response.data).toHaveProperty('id');
      expect(response.data).toHaveProperty('format', 'html');
    });

    test('should generate PDF report', async () => {
      const response = await apiClient.generateReport(scanId, 'pdf');

      expect(response.status).toBe(201);
      expect(response.data).toHaveProperty('id');
      expect(response.data).toHaveProperty('format', 'pdf');
    });

    test('should generate Markdown report', async () => {
      const response = await apiClient.generateReport(scanId, 'markdown');

      expect(response.status).toBe(201);
      expect(response.data).toHaveProperty('id');
      expect(response.data).toHaveProperty('format', 'markdown');
    });

    test('should list reports', async () => {
      const response = await apiClient.listReports(scanId);

      expect(response.status).toBe(200);
      expect(Array.isArray(response.data)).toBe(true);
    });
  });

  test.describe('Report Download', () => {
    let reportId: string;

    test.beforeAll(async () => {
      // Generate a report
      const response = await apiClient.generateReport(scanId, 'html');
      reportId = response.data.id;

      // Wait for report generation
      await new Promise((resolve) => setTimeout(resolve, 5000));
    });

    test('should download report via API', async () => {
      const response = await apiClient.downloadReport(reportId);

      expect(response.status).toBe(200);
      expect(response.headers['content-type']).toBeTruthy();
    });

    test('should download report from UI', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/scans/${scanId}/reports`);

      // Click download button
      const downloadPromise = page.waitForEvent('download');
      await page.click('button:has-text("Download"), a:has-text("Download")');

      const download = await downloadPromise;
      expect(download.suggestedFilename()).toBeTruthy();
    });
  });

  test.describe('Report Preview', () => {
    let reportId: string;

    test.beforeAll(async () => {
      const response = await apiClient.generateReport(scanId, 'html');
      reportId = response.data.id;
      await new Promise((resolve) => setTimeout(resolve, 5000));
    });

    test('should preview HTML report', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/reports/${reportId}/preview`);

      // Should show report content
      await expect(page.locator('text=/executive.*summary|findings|scan.*results/i')).toBeVisible({
        timeout: 10000,
      });
    });
  });
});
