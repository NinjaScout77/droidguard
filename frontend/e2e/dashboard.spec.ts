import { test, expect } from '@playwright/test';

/**
 * DroidGuard AI v2.0 - Dashboard E2E Tests
 */
test.describe('Dashboard', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
  });

  test('should display dashboard title and description', async ({ page }) => {
    await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();
    await expect(page.locator('text=Autonomous Android security testing platform')).toBeVisible();
  });

  test('should display stats cards', async ({ page }) => {
    await expect(page.locator('text=Active Scans')).toBeVisible();
    await expect(page.locator('text=Total Scans')).toBeVisible();
    await expect(page.locator('text=Total Findings')).toBeVisible();
    await expect(page.locator('text=Critical Issues')).toBeVisible();
  });

  test('should display quick actions section', async ({ page }) => {
    await expect(page.locator('text=Quick Actions')).toBeVisible();
    await expect(page.locator('text=+ New Scan')).toBeVisible();
    await expect(page.locator('text=View All Scans')).toBeVisible();
    await expect(page.locator('text=Manage Devices')).toBeVisible();
  });

  test('should display navigation header', async ({ page }) => {
    await expect(page.locator('nav >> text=Dashboard')).toBeVisible();
    await expect(page.locator('nav >> text=Scans')).toBeVisible();
    await expect(page.locator('nav >> text=Devices')).toBeVisible();
  });

  test('should navigate to scans page via quick action', async ({ page }) => {
    await page.click('text=View All Scans');
    await expect(page).toHaveURL(/\/scans/);
  });

  test('should navigate to new scan page', async ({ page }) => {
    await page.click('text=+ New Scan');
    await expect(page).toHaveURL(/\/scans\/new/);
  });

  test('should display recent scans section', async ({ page }) => {
    await expect(page.locator('text=Recent Scans')).toBeVisible();
    await expect(page.locator('text=Latest security scans')).toBeVisible();
  });

  test('should show loading or empty state for scans', async ({ page }) => {
    await page.waitForTimeout(1000);
    // Either loading state or empty state
    const hasLoading = await page.locator('text=Loading scans').count() > 0;
    const hasEmpty = await page.locator('text=No scans yet').count() > 0;
    expect(hasLoading || hasEmpty).toBeTruthy();
  });
});
