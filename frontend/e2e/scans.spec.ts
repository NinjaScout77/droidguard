import { test, expect } from '@playwright/test';

/**
 * DroidGuard AI v2.0 - Scans E2E Tests
 * Note: The /scans list page is not yet implemented.
 * These tests verify the scan-related functionality from the dashboard.
 */
test.describe('Scans Functionality', () => {
  test('dashboard should have link to new scan', async ({ page }) => {
    await page.goto('/');
    const newScanLink = page.locator('a[href="/scans/new"]');
    await expect(newScanLink).toBeVisible();
  });

  test('dashboard should have link to view all scans', async ({ page }) => {
    await page.goto('/');
    const viewScansLink = page.getByRole('link', { name: 'View All Scans' });
    await expect(viewScansLink).toBeVisible();
  });

  test('navigation should have scans link', async ({ page }) => {
    await page.goto('/');
    const navScansLink = page.locator('nav a[href="/scans"]');
    await expect(navScansLink).toBeVisible();
  });

  test('clicking scans nav link should navigate (even if 404)', async ({ page }) => {
    await page.goto('/');
    await page.click('nav >> text=Scans');
    // The page might be 404 but navigation should work
    await expect(page).toHaveURL(/\/scans/);
  });
});
