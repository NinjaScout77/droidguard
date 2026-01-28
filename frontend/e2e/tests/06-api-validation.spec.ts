import { test, expect } from '@playwright/test';
import { APIClient } from '../utils/api-client';
import path from 'path';

test.describe('API Endpoint Validation', () => {
  let apiClient: APIClient;
  const testEmail = `api-test-${Date.now()}@example.com`;
  const testPassword = 'SecurePass123!';
  const testName = 'API Test User';
  const sieveAPKPath = path.join(process.env.HOME || '', 'Downloads', 'sieve.apk');

  test.beforeAll(async () => {
    apiClient = new APIClient('http://localhost:8000');
  });

  test.describe('Health & Status Endpoints', () => {
    test('GET /health - should return healthy status', async () => {
      const response = await apiClient.healthCheck();

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('status', 'healthy');
      expect(response.data).toHaveProperty('version');
      expect(response.data).toHaveProperty('environment');
    });

    test('GET /api/v1/status - should return system status', async () => {
      const response = await apiClient.getStatus();

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('uptime');
    });
  });

  test.describe('Authentication Endpoints', () => {
    test('POST /api/auth/register - should register new user', async () => {
      const response = await apiClient.register(testEmail, testPassword, testName);

      expect(response.status).toBe(201);
      expect(response.data).toHaveProperty('id');
      expect(response.data).toHaveProperty('email', testEmail);
      expect(response.data).toHaveProperty('name', testName);
    });

    test('POST /api/auth/register - should reject duplicate email', async () => {
      try {
        await apiClient.register(testEmail, testPassword, testName);
        expect(true).toBe(false); // Should not reach here
      } catch (error: any) {
        expect(error.response?.status).toBe(400);
        expect(error.response?.data).toHaveProperty('detail');
      }
    });

    test('POST /api/auth/login - should login with valid credentials', async () => {
      const response = await apiClient.login(testEmail, testPassword);

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('access_token');
      expect(response.data).toHaveProperty('token_type', 'bearer');
    });

    test('POST /api/auth/login - should reject invalid credentials', async () => {
      try {
        await apiClient.login(testEmail, 'WrongPassword');
        expect(true).toBe(false);
      } catch (error: any) {
        expect(error.response?.status).toBe(401);
      }
    });

    test('GET /api/auth/me - should return current user', async () => {
      await apiClient.login(testEmail, testPassword);
      const response = await apiClient.getMe();

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('email', testEmail);
    });

    test('GET /api/auth/me - should reject without token', async () => {
      apiClient.clearToken();

      try {
        await apiClient.getMe();
        expect(true).toBe(false);
      } catch (error: any) {
        expect(error.response?.status).toBe(401);
      }

      // Re-login for other tests
      await apiClient.login(testEmail, testPassword);
    });
  });

  test.describe('APK Endpoints', () => {
    let apkId: string;

    test('POST /api/v1/apks/upload - should upload APK', async () => {
      const response = await apiClient.uploadAPK(sieveAPKPath);

      expect(response.status).toBe(201);
      expect(response.data).toHaveProperty('id');
      expect(response.data).toHaveProperty('filename');
      expect(response.data).toHaveProperty('package_name');
      expect(response.data).toHaveProperty('version_name');

      apkId = response.data.id;
    });

    test('GET /api/v1/apks/ - should list APKs', async () => {
      const response = await apiClient.listAPKs();

      expect(response.status).toBe(200);
      expect(Array.isArray(response.data)).toBe(true);
      expect(response.data.length).toBeGreaterThan(0);
    });

    test('GET /api/v1/apks/:id - should get APK details', async () => {
      const response = await apiClient.getAPK(apkId);

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('id', apkId);
      expect(response.data).toHaveProperty('manifest');
      expect(response.data).toHaveProperty('permissions');
    });

    test('GET /api/v1/apks/:id - should return 404 for invalid ID', async () => {
      try {
        await apiClient.getAPK('00000000-0000-0000-0000-000000000000');
        expect(true).toBe(false);
      } catch (error: any) {
        expect(error.response?.status).toBe(404);
      }
    });

    test('DELETE /api/v1/apks/:id - should delete APK', async () => {
      const response = await apiClient.deleteAPK(apkId);

      expect(response.status).toBe(204);

      // Verify deletion
      try {
        await apiClient.getAPK(apkId);
        expect(true).toBe(false);
      } catch (error: any) {
        expect(error.response?.status).toBe(404);
      }
    });
  });

  test.describe('Device Endpoints', () => {
    let deviceId: string;

    test('POST /api/v1/devices/ - should register device', async () => {
      const response = await apiClient.registerDevice(
        'test-device-api',
        'Test Device',
        'emulator-5554'
      );

      expect(response.status).toBe(201);
      expect(response.data).toHaveProperty('id');
      expect(response.data).toHaveProperty('device_id', 'test-device-api');

      deviceId = response.data.id;
    });

    test('GET /api/v1/devices/ - should list devices', async () => {
      const response = await apiClient.listDevices();

      expect(response.status).toBe(200);
      expect(Array.isArray(response.data)).toBe(true);
    });

    test('GET /api/v1/devices/:id - should get device details', async () => {
      const response = await apiClient.getDevice(deviceId);

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('id', deviceId);
    });

    test('GET /api/v1/devices/:id - should return 404 for invalid ID', async () => {
      try {
        await apiClient.getDevice('00000000-0000-0000-0000-000000000000');
        expect(true).toBe(false);
      } catch (error: any) {
        expect(error.response?.status).toBe(404);
      }
    });
  });

  test.describe('Scan Endpoints', () => {
    let apkId: string;
    let deviceId: string;
    let scanId: string;

    test.beforeAll(async () => {
      // Setup APK and device
      const apkResponse = await apiClient.uploadAPK(sieveAPKPath);
      apkId = apkResponse.data.id;

      const deviceResponse = await apiClient.registerDevice(
        'scan-test-device',
        'Scan Test Device',
        'emulator-5554'
      );
      deviceId = deviceResponse.data.id;
    });

    test('POST /api/v1/scans/ - should create scan', async () => {
      const response = await apiClient.createScan(apkId, deviceId, 'manual');

      expect(response.status).toBe(201);
      expect(response.data).toHaveProperty('id');
      expect(response.data).toHaveProperty('status', 'pending');
      expect(response.data).toHaveProperty('apk_id', apkId);

      scanId = response.data.id;
    });

    test('POST /api/v1/scans/ - should validate required fields', async () => {
      try {
        await apiClient.client.post('/api/v1/scans/', {
          // Missing required fields
        });
        expect(true).toBe(false);
      } catch (error: any) {
        expect(error.response?.status).toBe(422);
      }
    });

    test('GET /api/v1/scans/ - should list scans', async () => {
      const response = await apiClient.listScans();

      expect(response.status).toBe(200);
      expect(Array.isArray(response.data)).toBe(true);
    });

    test('GET /api/v1/scans/:id - should get scan details', async () => {
      const response = await apiClient.getScan(scanId);

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('id', scanId);
      expect(response.data).toHaveProperty('status');
    });

    test('POST /api/v1/scans/:id/start - should start scan', async () => {
      const response = await apiClient.startScan(scanId);

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('status', 'running');
    });

    test('POST /api/v1/scans/:id/pause - should pause scan', async () => {
      // Wait a bit for scan to be running
      await new Promise((resolve) => setTimeout(resolve, 2000));

      const response = await apiClient.pauseScan(scanId);

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('status', 'paused');
    });

    test('POST /api/v1/scans/:id/cancel - should cancel scan', async () => {
      const response = await apiClient.cancelScan(scanId);

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('status', 'cancelled');
    });
  });

  test.describe('Findings Endpoints', () => {
    let scanId: string;

    test.beforeAll(async () => {
      // Create and start a scan
      const apkResponse = await apiClient.uploadAPK(sieveAPKPath);
      const deviceResponse = await apiClient.registerDevice(
        'findings-test-device',
        'Findings Device',
        'emulator-5554'
      );

      const scanResponse = await apiClient.createScan(
        apkResponse.data.id,
        deviceResponse.data.id,
        'manual'
      );
      scanId = scanResponse.data.id;

      await apiClient.startScan(scanId);

      // Wait for findings
      await new Promise((resolve) => setTimeout(resolve, 30000));
    });

    test('GET /api/v1/findings/ - should list all findings', async () => {
      const response = await apiClient.listFindings();

      expect(response.status).toBe(200);
      expect(Array.isArray(response.data)).toBe(true);
    });

    test('GET /api/v1/findings/?scan_id=X - should filter by scan', async () => {
      const response = await apiClient.listFindings(scanId);

      expect(response.status).toBe(200);
      expect(Array.isArray(response.data)).toBe(true);

      if (response.data.length > 0) {
        expect(response.data[0]).toHaveProperty('scan_id', scanId);
      }
    });

    test('POST /api/v1/findings/filter - should filter findings', async () => {
      const response = await apiClient.filterFindings({
        severity: 'high',
        scan_id: scanId,
      });

      expect(response.status).toBe(200);
      expect(Array.isArray(response.data)).toBe(true);
    });

    test('GET /api/v1/findings/:id - should get finding details', async () => {
      const listResponse = await apiClient.listFindings(scanId);

      if (listResponse.data.length > 0) {
        const findingId = listResponse.data[0].id;
        const response = await apiClient.getFinding(findingId);

        expect(response.status).toBe(200);
        expect(response.data).toHaveProperty('id', findingId);
        expect(response.data).toHaveProperty('title');
        expect(response.data).toHaveProperty('severity');
      }
    });
  });

  test.describe('Decision Endpoints', () => {
    test('GET /api/v1/decisions/pending - should list pending decisions', async () => {
      const response = await apiClient.getPendingDecisions();

      expect(response.status).toBe(200);
      expect(Array.isArray(response.data)).toBe(true);
    });

    test('POST /api/v1/decisions/:id/submit - should submit decision', async () => {
      const pendingResponse = await apiClient.getPendingDecisions();

      if (pendingResponse.data.length > 0) {
        const decisionId = pendingResponse.data[0].id;

        const response = await apiClient.submitDecision(decisionId, 'approve', 'Test approval');

        expect(response.status).toBe(200);
        expect(response.data).toHaveProperty('status', 'approved');
      }
    });

    test('POST /api/v1/decisions/:id/submit - should validate action', async () => {
      const pendingResponse = await apiClient.getPendingDecisions();

      if (pendingResponse.data.length > 0) {
        const decisionId = pendingResponse.data[0].id;

        try {
          await apiClient.client.post(`/api/v1/decisions/${decisionId}/submit`, {
            action: 'invalid_action',
          });
          expect(true).toBe(false);
        } catch (error: any) {
          expect(error.response?.status).toBe(422);
        }
      }
    });
  });

  test.describe('Report Endpoints', () => {
    let scanId: string;
    let reportId: string;

    test.beforeAll(async () => {
      // Create a completed scan
      const apkResponse = await apiClient.uploadAPK(sieveAPKPath);
      const deviceResponse = await apiClient.registerDevice(
        'report-test-device',
        'Report Device',
        'emulator-5554'
      );

      const scanResponse = await apiClient.createScan(
        apkResponse.data.id,
        deviceResponse.data.id,
        'manual'
      );
      scanId = scanResponse.data.id;

      await apiClient.startScan(scanId);
      await new Promise((resolve) => setTimeout(resolve, 30000));
    });

    test('GET /api/v1/reports/ - should list reports', async () => {
      const response = await apiClient.listReports();

      expect(response.status).toBe(200);
      expect(Array.isArray(response.data)).toBe(true);
    });

    test('GET /api/v1/reports/?scan_id=X - should filter by scan', async () => {
      const response = await apiClient.listReports(scanId);

      expect(response.status).toBe(200);
      expect(Array.isArray(response.data)).toBe(true);
    });

    test('POST /api/v1/reports/generate - should generate report', async () => {
      const response = await apiClient.generateReport(scanId, 'html');

      expect(response.status).toBe(201);
      expect(response.data).toHaveProperty('id');
      expect(response.data).toHaveProperty('format', 'html');

      reportId = response.data.id;
    });

    test('POST /api/v1/reports/generate - should validate format', async () => {
      try {
        await apiClient.client.post('/api/v1/reports/generate', {
          scan_id: scanId,
          format: 'invalid_format',
        });
        expect(true).toBe(false);
      } catch (error: any) {
        expect(error.response?.status).toBe(422);
      }
    });

    test('GET /api/v1/reports/:id/download - should download report', async () => {
      // Wait for report generation
      await new Promise((resolve) => setTimeout(resolve, 5000));

      const response = await apiClient.downloadReport(reportId);

      expect(response.status).toBe(200);
      expect(response.headers['content-type']).toBeTruthy();
    });
  });

  test.describe('Error Handling', () => {
    test('should return 401 for unauthorized requests', async () => {
      apiClient.clearToken();

      try {
        await apiClient.listAPKs();
        expect(true).toBe(false);
      } catch (error: any) {
        expect(error.response?.status).toBe(401);
      }

      await apiClient.login(testEmail, testPassword);
    });

    test('should return 404 for non-existent resources', async () => {
      try {
        await apiClient.getAPK('00000000-0000-0000-0000-000000000000');
        expect(true).toBe(false);
      } catch (error: any) {
        expect(error.response?.status).toBe(404);
      }
    });

    test('should return 400 for malformed requests', async () => {
      try {
        await apiClient.client.post('/api/v1/scans/', {
          invalid_field: 'test',
        });
        expect(true).toBe(false);
      } catch (error: any) {
        expect([400, 422]).toContain(error.response?.status);
      }
    });

    test('should return 422 for validation errors', async () => {
      try {
        await apiClient.register('invalid-email', 'short', 'Name');
        expect(true).toBe(false);
      } catch (error: any) {
        expect(error.response?.status).toBe(422);
      }
    });
  });
});
