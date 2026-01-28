import { test, expect } from '@playwright/test';
import { APIClient } from '../utils/api-client';
import { WebSocketClient } from '../utils/websocket-client';
import { LoginPage } from '../utils/pages/login.page';
import { ScanPage } from '../utils/pages/scan.page';
import path from 'path';

test.describe('Complete Scan Workflow', () => {
  let apiClient: APIClient;
  let wsClient: WebSocketClient;
  const testEmail = `scan-test-${Date.now()}@example.com`;
  const testPassword = 'SecurePass123!';
  const testName = 'Scan Test User';
  const sieveAPKPath = path.join(process.env.HOME || '', 'Downloads', 'sieve.apk');
  let apkId: string;
  let deviceId: string;
  let token: string;

  test.beforeAll(async () => {
    apiClient = new APIClient('http://localhost:8000');
    wsClient = new WebSocketClient();

    // Register and login
    try {
      await apiClient.register(testEmail, testPassword, testName);
    } catch (error) {
      // Ignore if user exists
    }

    const loginResponse = await apiClient.login(testEmail, testPassword);
    token = loginResponse.data.access_token;

    // Upload APK
    const apkResponse = await apiClient.uploadAPK(sieveAPKPath);
    apkId = apkResponse.data.id;

    // Register a device
    const deviceResponse = await apiClient.registerDevice(
      'test-device-1',
      'Test Android Device',
      'emulator-5554'
    );
    deviceId = deviceResponse.data.id;
  });

  test.afterEach(() => {
    if (wsClient.isConnected()) {
      wsClient.disconnect();
    }
  });

  test.describe('Scan Creation', () => {
    test('should display new scan form', async ({ page }) => {
      const loginPage = new LoginPage(page);
      const scanPage = new ScanPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await scanPage.goto();

      // Should show form fields
      await expect(scanPage.apkSelect).toBeVisible();
      await expect(scanPage.deviceSelect).toBeVisible();
      await expect(scanPage.autonomyLevelSelect).toBeVisible();
      await expect(scanPage.startScanButton).toBeVisible();
    });

    test('should create scan via UI', async ({ page }) => {
      const loginPage = new LoginPage(page);
      const scanPage = new ScanPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await scanPage.goto();

      // Fill form and create scan
      await scanPage.createScan(apkId, deviceId, 'supervised');

      // Should redirect to scan details
      await expect(page).toHaveURL(/\/scans\/[a-f0-9-]+/);
    });

    test('should create scan via API', async () => {
      const response = await apiClient.createScan(apkId, deviceId, 'supervised');

      expect(response.status).toBe(201);
      expect(response.data).toHaveProperty('id');
      expect(response.data).toHaveProperty('status', 'pending');
      expect(response.data).toHaveProperty('apk_id', apkId);
      expect(response.data).toHaveProperty('device_id', deviceId);
    });
  });

  test.describe('WebSocket Real-Time Updates', () => {
    let scanId: string;

    test.beforeEach(async () => {
      // Create a new scan for each test
      const response = await apiClient.createScan(apkId, deviceId, 'supervised');
      scanId = response.data.id;
    });

    test('should connect to scan WebSocket', async () => {
      await wsClient.connect(scanId, token);
      expect(wsClient.isConnected()).toBe(true);
    });

    test('should receive scan started message', async () => {
      await wsClient.connect(scanId, token);

      // Start the scan
      await apiClient.startScan(scanId);

      // Wait for started message
      const message = await wsClient.waitForMessage('scan.started', 10000);

      expect(message).toBeDefined();
      expect(message.type).toBe('scan.started');
      expect(message.data).toHaveProperty('scan_id', scanId);
    });

    test('should receive phase updates', async () => {
      await wsClient.connect(scanId, token);

      // Start scan
      await apiClient.startScan(scanId);

      // Wait for recon phase
      const reconMessage = await wsClient.waitForMessage('phase.started', 30000);

      expect(reconMessage).toBeDefined();
      expect(reconMessage.data.phase).toMatch(/recon/i);
    });

    test('should receive finding notifications', async () => {
      await wsClient.connect(scanId, token);

      // Start scan
      await apiClient.startScan(scanId);

      // Wait for a finding
      const findingMessage = await wsClient.waitForMessage('finding.discovered', 60000);

      expect(findingMessage).toBeDefined();
      expect(findingMessage.data).toHaveProperty('finding');
      expect(findingMessage.data.finding).toHaveProperty('title');
      expect(findingMessage.data.finding).toHaveProperty('severity');
    });
  });

  test.describe('Scan Progress Tracking', () => {
    let scanId: string;

    test.beforeEach(async () => {
      const response = await apiClient.createScan(apkId, deviceId, 'supervised');
      scanId = response.data.id;
    });

    test('should display scan progress in UI', async ({ page }) => {
      const loginPage = new LoginPage(page);
      const scanPage = new ScanPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await scanPage.gotoScan(scanId);

      // Start scan
      await apiClient.startScan(scanId);

      // Should show progress
      await expect(scanPage.progressBar).toBeVisible({ timeout: 10000 });
      await expect(scanPage.currentPhase).toBeVisible();
    });

    test('should track all scan phases', async ({ page }) => {
      const loginPage = new LoginPage(page);
      const scanPage = new ScanPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await scanPage.gotoScan(scanId);
      await wsClient.connect(scanId, token);

      // Start scan
      await apiClient.startScan(scanId);

      // Wait for each phase
      const phases = ['Recon', 'Attack', 'Exploit', 'Report'];

      for (const phase of phases) {
        await scanPage.waitForPhase(phase, 120000);
        console.log(`[Test] Phase completed: ${phase}`);
      }
    });

    test('should display findings as discovered', async ({ page }) => {
      const loginPage = new LoginPage(page);
      const scanPage = new ScanPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await scanPage.gotoScan(scanId);

      // Start scan
      await apiClient.startScan(scanId);

      // Wait for findings to appear
      await expect(scanPage.findingsList).toBeVisible({ timeout: 60000 });

      // Get findings count
      const findings = await scanPage.getFindings();
      expect(findings.length).toBeGreaterThan(0);
    });
  });

  test.describe('Scan Controls', () => {
    let scanId: string;

    test.beforeEach(async () => {
      const response = await apiClient.createScan(apkId, deviceId, 'supervised');
      scanId = response.data.id;
    });

    test('should start scan', async () => {
      const response = await apiClient.startScan(scanId);

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('status', 'running');
    });

    test('should pause scan', async ({ page }) => {
      const loginPage = new LoginPage(page);
      const scanPage = new ScanPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await scanPage.gotoScan(scanId);

      // Start scan
      await apiClient.startScan(scanId);

      // Wait a bit
      await page.waitForTimeout(5000);

      // Pause
      await scanPage.pauseScan();

      // Verify paused
      const scanResponse = await apiClient.getScan(scanId);
      expect(scanResponse.data.status).toBe('paused');
    });

    test('should resume scan', async () => {
      // Start scan
      await apiClient.startScan(scanId);

      // Pause it
      await apiClient.pauseScan(scanId);

      // Resume (start again)
      const response = await apiClient.startScan(scanId);

      expect(response.status).toBe(200);
      expect(response.data.status).toBe('running');
    });

    test('should cancel scan', async ({ page }) => {
      const loginPage = new LoginPage(page);
      const scanPage = new ScanPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await scanPage.gotoScan(scanId);

      // Start scan
      await apiClient.startScan(scanId);

      // Wait a bit
      await page.waitForTimeout(3000);

      // Cancel
      await scanPage.cancelScan();

      // Verify cancelled
      const scanResponse = await apiClient.getScan(scanId);
      expect(scanResponse.data.status).toBe('cancelled');
    });
  });

  test.describe('Full Scan Completion', () => {
    test('should complete full scan workflow', async ({ page }) => {
      const loginPage = new LoginPage(page);
      const scanPage = new ScanPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      // Create new scan
      const scanResponse = await apiClient.createScan(apkId, deviceId, 'manual');
      const scanId = scanResponse.data.id;

      await scanPage.gotoScan(scanId);
      await wsClient.connect(scanId, token);

      // Start scan
      await apiClient.startScan(scanId);

      // Wait for completion (with generous timeout)
      await scanPage.waitForCompletion(300000); // 5 minutes

      // Verify scan status
      const finalScan = await apiClient.getScan(scanId);
      expect(finalScan.data.status).toBe('completed');

      // Should have findings
      const findings = await apiClient.listFindings(scanId);
      expect(findings.data.length).toBeGreaterThan(0);

      // Should have report
      const reports = await apiClient.listReports(scanId);
      expect(reports.data.length).toBeGreaterThan(0);
    }, 360000); // 6 minute timeout for full scan
  });

  test.describe('Scan List', () => {
    test('should list all scans', async () => {
      const response = await apiClient.listScans();

      expect(response.status).toBe(200);
      expect(Array.isArray(response.data)).toBe(true);
    });

    test('should display scans in UI', async ({ page }) => {
      const loginPage = new LoginPage(page);

      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/scans');

      // Should see scans table
      await expect(page.locator('table, [data-testid="scans-table"]')).toBeVisible();
    });
  });
});
