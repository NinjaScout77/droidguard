import { test, expect } from '@playwright/test';

/**
 * DroidGuard AI v2.0 - Navigation E2E Tests
 */
test.describe('Navigation', () => {
  test('should load home page without errors', async ({ page }) => {
    const response = await page.goto('/');
    expect(response?.status()).toBe(200);
  });

  test('page should have proper title', async ({ page }) => {
    await page.goto('/');
    await expect(page).toHaveTitle(/DroidGuard/);
  });

  test('should display DroidGuard branding', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByRole('heading', { name: 'DroidGuard AI' })).toBeVisible();
    await expect(page.locator('span:has-text("v2.0")')).toBeVisible();
  });

  test('should navigate to scans page via nav', async ({ page }) => {
    await page.goto('/');
    await page.click('nav >> text=Scans');
    await expect(page).toHaveURL(/\/scans/);
  });

  test('should navigate to devices page', async ({ page }) => {
    await page.goto('/');
    await page.click('nav >> text=Devices');
    await expect(page).toHaveURL(/\/devices/);
  });

  test('should navigate back to dashboard', async ({ page }) => {
    await page.goto('/scans');
    await page.click('nav >> text=Dashboard');
    await expect(page).toHaveURL('/');
  });

  test('should be responsive on mobile viewport', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto('/');
    await expect(page.locator('h1:has-text("Dashboard")')).toBeVisible();
  });

  test('should be responsive on tablet viewport', async ({ page }) => {
    await page.setViewportSize({ width: 768, height: 1024 });
    await page.goto('/');
    await expect(page.locator('h1:has-text("Dashboard")')).toBeVisible();
  });

  test('should be responsive on desktop viewport', async ({ page }) => {
    await page.setViewportSize({ width: 1920, height: 1080 });
    await page.goto('/');
    await expect(page.locator('h1:has-text("Dashboard")')).toBeVisible();
  });

  test('should display footer', async ({ page }) => {
    await page.goto('/');
    await expect(page.locator('text=DroidGuard AI v2.0 - Autonomous Android Security Testing')).toBeVisible();
  });
});
