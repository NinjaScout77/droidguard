import { test, expect } from '@playwright/test';
import { APIClient } from '../utils/api-client';
import { LoginPage } from '../utils/pages/login.page';
import { DashboardPage } from '../utils/pages/dashboard.page';

test.describe('Authentication Flow', () => {
  let apiClient: APIClient;
  const testEmail = `test-${Date.now()}@example.com`;
  const testPassword = 'SecurePass123!';
  const testName = 'Test User';

  test.beforeEach(() => {
    apiClient = new APIClient('http://localhost:8000');
  });

  test.describe('Registration', () => {
    test('should display registration form', async ({ page }) => {
      await page.goto('/register');

      await expect(page.locator('input[name="email"]')).toBeVisible();
      await expect(page.locator('input[name="password"]')).toBeVisible();
      await expect(page.locator('input[name="name"]')).toBeVisible();
      await expect(page.locator('button[type="submit"]')).toBeVisible();
    });

    test('should validate email format', async ({ page }) => {
      await page.goto('/register');

      await page.fill('input[name="email"]', 'invalid-email');
      await page.fill('input[name="password"]', testPassword);
      await page.fill('input[name="name"]', testName);
      await page.click('button[type="submit"]');

      // Should show validation error
      await expect(page.locator('text=/invalid.*email/i')).toBeVisible();
    });

    test('should validate password strength', async ({ page }) => {
      await page.goto('/register');

      await page.fill('input[name="email"]', testEmail);
      await page.fill('input[name="password"]', 'weak');
      await page.fill('input[name="name"]', testName);
      await page.click('button[type="submit"]');

      // Should show password strength error
      await expect(page.locator('text=/password.*weak|password.*short/i')).toBeVisible();
    });

    test('should register new user successfully', async ({ page }) => {
      await page.goto('/register');

      await page.fill('input[name="email"]', testEmail);
      await page.fill('input[name="password"]', testPassword);
      await page.fill('input[name="name"]', testName);
      await page.click('button[type="submit"]');

      // Should redirect to login or dashboard
      await page.waitForURL(/\/(login|dashboard)/, { timeout: 10000 });
    });

    test('should prevent duplicate email registration', async ({ page }) => {
      // Register first user via API
      await apiClient.register(testEmail, testPassword, testName);

      // Try to register again via UI
      await page.goto('/register');
      await page.fill('input[name="email"]', testEmail);
      await page.fill('input[name="password"]', testPassword);
      await page.fill('input[name="name"]', testName);
      await page.click('button[type="submit"]');

      // Should show error about existing email
      await expect(page.locator('text=/email.*exists|already.*registered/i')).toBeVisible();
    });
  });

  test.describe('Login', () => {
    test.beforeAll(async () => {
      // Create test user for login tests
      const client = new APIClient('http://localhost:8000');
      try {
        await client.register(testEmail, testPassword, testName);
      } catch (error) {
        // User might already exist, ignore error
      }
    });

    test('should display login form', async ({ page }) => {
      const loginPage = new LoginPage(page);
      await loginPage.goto();

      await expect(loginPage.emailInput).toBeVisible();
      await expect(loginPage.passwordInput).toBeVisible();
      await expect(loginPage.loginButton).toBeVisible();
    });

    test('should login with valid credentials', async ({ page }) => {
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);

      // Should redirect to dashboard
      await loginPage.expectLoggedIn();
      await expect(page).toHaveURL(/\/dashboard/);
    });

    test('should reject invalid credentials', async ({ page }) => {
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(testEmail, 'WrongPassword123!');

      // Should show error
      await loginPage.expectError();
    });

    test('should persist session after page reload', async ({ page }) => {
      const loginPage = new LoginPage(page);
      const dashboardPage = new DashboardPage(page);

      // Login
      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);
      await dashboardPage.expectDashboardLoaded();

      // Reload page
      await page.reload();

      // Should still be logged in
      await expect(page).toHaveURL(/\/dashboard/);
    });
  });

  test.describe('Logout', () => {
    test('should logout and redirect to login', async ({ page }) => {
      const loginPage = new LoginPage(page);
      const dashboardPage = new DashboardPage(page);

      // Login first
      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);
      await dashboardPage.expectDashboardLoaded();

      // Logout
      await dashboardPage.logout();

      // Should redirect to login
      await expect(page).toHaveURL(/\/login/);
    });

    test('should clear session on logout', async ({ page }) => {
      const loginPage = new LoginPage(page);
      const dashboardPage = new DashboardPage(page);

      // Login
      await loginPage.goto();
      await loginPage.login(testEmail, testPassword);
      await dashboardPage.expectDashboardLoaded();

      // Logout
      await dashboardPage.logout();

      // Try to access dashboard directly
      await page.goto('/dashboard');

      // Should redirect to login
      await expect(page).toHaveURL(/\/login/);
    });
  });

  test.describe('API Authentication', () => {
    test('should authenticate via API', async () => {
      const response = await apiClient.login(testEmail, testPassword);

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('access_token');
      expect(response.data).toHaveProperty('token_type', 'bearer');
    });

    test('should access protected endpoint with token', async () => {
      // Login to get token
      await apiClient.login(testEmail, testPassword);

      // Access protected endpoint
      const response = await apiClient.getMe();

      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('email', testEmail);
    });

    test('should reject request without token', async () => {
      apiClient.clearToken();

      try {
        await apiClient.getMe();
        expect(true).toBe(false); // Should not reach here
      } catch (error: any) {
        expect(error.response?.status).toBe(401);
      }
    });
  });
});
