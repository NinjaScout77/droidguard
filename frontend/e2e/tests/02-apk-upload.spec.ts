import { test, expect } from '@playwright/test';
import { APIClient } from '../utils/api-client';
import { LoginPage } from '../utils/pages/login.page';
import path from 'path';
import fs from 'fs';

test.describe('APK Upload & Analysis', () => {
  let apiClient: APIClient;
  const testEmail = `apk-test-${Date.now()}@example.com`;
  const testPassword = 'SecurePass123!';
  const testName = 'APK Test User';
  const sieveAPKPath = path.join(process.env.HOME || '', 'Downloads', 'sieve.apk');

  test.beforeAll(async () => {
    // Verify APK exists
    if (!fs.existsSync(sieveAPKPath)) {
      throw new Error(`Test APK not found at ${sieveAPKPath}`);
    }

    // Create test user
    apiClient = new APIClient('http://localhost:8000');
    try {
      await apiClient.register(testEmail, testPassword, testName);
    } catch (error) {
      // User might exist, ignore
    }
    await apiClient.login(testEmail, testPassword);
  });

  test.describe('Upload Interface', () => {
    test('should display upload button/area', async ({ page }) => {
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      // Navigate to upload page
      await page.goto('/apks/upload');

      // Should see upload interface
      await expect(
        page.locator('input[type="file"], [data-testid="file-upload"]')
      ).toBeVisible();
    });

    test('should show drag and drop area', async ({ page }) => {
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/apks/upload');

      // Should have drag-drop zone
      await expect(
        page.locator('[data-testid="drop-zone"], .drop-zone, text=/drag.*drop/i')
      ).toBeVisible();
    });
  });

  test.describe('File Upload', () => {
    test('should upload APK via file input', async ({ page }) => {
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/apks/upload');

      // Upload file
      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles(sieveAPKPath);

      // Should show success message or redirect
      await expect(
        page.locator('text=/upload.*success|uploaded/i')
      ).toBeVisible({ timeout: 30000 });
    });

    test('should upload APK via drag and drop', async ({ page }) => {
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/apks/upload');

      // Simulate drag and drop
      const dropZone = page.locator('[data-testid="drop-zone"], .drop-zone').first();
      const fileBuffer = fs.readFileSync(sieveAPKPath);

      // Create file object
      await page.evaluate(
        async ({ fileName, fileContent }) => {
          const blob = new Blob([new Uint8Array(fileContent)], {
            type: 'application/vnd.android.package-archive',
          });
          const file = new File([blob], fileName, {
            type: 'application/vnd.android.package-archive',
          });

          const dataTransfer = new DataTransfer();
          dataTransfer.items.add(file);

          const dropEvent = new DragEvent('drop', {
            bubbles: true,
            dataTransfer,
          });

          document.querySelector('[data-testid="drop-zone"], .drop-zone')?.dispatchEvent(dropEvent);
        },
        { fileName: 'sieve.apk', fileContent: Array.from(fileBuffer) }
      );

      // Should show success
      await expect(
        page.locator('text=/upload.*success|uploaded/i')
      ).toBeVisible({ timeout: 30000 });
    });

    test('should reject non-APK files', async ({ page }) => {
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/apks/upload');

      // Create a fake text file
      const tmpFile = '/tmp/test-file.txt';
      fs.writeFileSync(tmpFile, 'This is not an APK');

      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles(tmpFile);

      // Should show error
      await expect(
        page.locator('text=/invalid.*file|only.*apk/i')
      ).toBeVisible({ timeout: 10000 });

      // Cleanup
      fs.unlinkSync(tmpFile);
    });

    test('should upload APK via API', async () => {
      const response = await apiClient.uploadAPK(sieveAPKPath);

      expect(response.status).toBe(201);
      expect(response.data).toHaveProperty('id');
      expect(response.data).toHaveProperty('filename');
      expect(response.data.filename).toContain('sieve');
    });
  });

  test.describe('APK List', () => {
    let uploadedAPKId: string;

    test.beforeAll(async () => {
      // Upload an APK for listing tests
      const response = await apiClient.uploadAPK(sieveAPKPath);
      uploadedAPKId = response.data.id;
    });

    test('should display uploaded APKs', async ({ page }) => {
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto('/apks');

      // Should see APK in list
      await expect(page.locator('text=/sieve/i')).toBeVisible({ timeout: 10000 });
    });

    test('should list APKs via API', async () => {
      const response = await apiClient.listAPKs();

      expect(response.status).toBe(200);
      expect(Array.isArray(response.data)).toBe(true);
      expect(response.data.length).toBeGreaterThan(0);
      expect(response.data[0]).toHaveProperty('id');
      expect(response.data[0]).toHaveProperty('filename');
    });
  });

  test.describe('APK Details & Analysis', () => {
    let uploadedAPKId: string;

    test.beforeAll(async () => {
      // Upload an APK
      const response = await apiClient.uploadAPK(sieveAPKPath);
      uploadedAPKId = response.data.id;
    });

    test('should display APK details', async ({ page }) => {
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/apks/${uploadedAPKId}`);

      // Should show APK details
      await expect(page.locator('text=/package.*name/i')).toBeVisible();
      await expect(page.locator('text=/version/i')).toBeVisible();
    });

    test('should show APK metadata via API', async () => {
      const response = await apiClient.getAPK(uploadedAPKId);

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('id', uploadedAPKId);
      expect(response.data).toHaveProperty('package_name');
      expect(response.data).toHaveProperty('version_name');
      expect(response.data).toHaveProperty('version_code');
    });

    test('should display permissions', async ({ page }) => {
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/apks/${uploadedAPKId}`);

      // Should show permissions section
      await expect(page.locator('text=/permissions/i')).toBeVisible();
    });

    test('should display exported components', async ({ page }) => {
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/apks/${uploadedAPKId}`);

      // Should show components
      await expect(
        page.locator('text=/activities|services|receivers|providers/i')
      ).toBeVisible();
    });
  });

  test.describe('APK Deletion', () => {
    test('should delete APK', async ({ page }) => {
      // Upload APK first
      const uploadResponse = await apiClient.uploadAPK(sieveAPKPath);
      const apkId = uploadResponse.data.id;

      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      await page.goto(`/apks/${apkId}`);

      // Click delete button
      await page.click('button:has-text("Delete")');

      // Confirm deletion
      await page.click('button:has-text("Confirm")');

      // Should redirect to APK list
      await expect(page).toHaveURL(/\/apks$/);

      // Verify deletion via API
      try {
        await apiClient.getAPK(apkId);
        expect(true).toBe(false); // Should not reach here
      } catch (error: any) {
        expect(error.response?.status).toBe(404);
      }
    });

    test('should delete APK via API', async () => {
      // Upload APK first
      const uploadResponse = await apiClient.uploadAPK(sieveAPKPath);
      const apkId = uploadResponse.data.id;

      // Delete it
      const deleteResponse = await apiClient.deleteAPK(apkId);
      expect(deleteResponse.status).toBe(204);

      // Verify it's gone
      try {
        await apiClient.getAPK(apkId);
        expect(true).toBe(false);
      } catch (error: any) {
        expect(error.response?.status).toBe(404);
      }
    });
  });
});
