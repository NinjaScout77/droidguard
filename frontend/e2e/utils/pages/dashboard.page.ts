import { Page, Locator } from '@playwright/test';

export class DashboardPage {
  readonly page: Page;
  readonly newScanButton: Locator;
  readonly uploadAPKButton: Locator;
  readonly scansTable: Locator;
  readonly findingsTable: Locator;
  readonly reportsLink: Locator;
  readonly devicesLink: Locator;
  readonly profileMenu: Locator;
  readonly logoutButton: Locator;

  constructor(page: Page) {
    this.page = page;
    this.newScanButton = page.locator('button:has-text("New Scan"), a:has-text("New Scan")');
    this.uploadAPKButton = page.locator('button:has-text("Upload APK"), a:has-text("Upload")');
    this.scansTable = page.locator('[data-testid="scans-table"], table:has-text("Scans")');
    this.findingsTable = page.locator('[data-testid="findings-table"], table:has-text("Findings")');
    this.reportsLink = page.locator('a:has-text("Reports"), nav a[href*="report"]');
    this.devicesLink = page.locator('a:has-text("Devices"), nav a[href*="device"]');
    this.profileMenu = page.locator('[data-testid="profile-menu"], button:has-text("Profile")');
    this.logoutButton = page.locator('button:has-text("Logout"), button:has-text("Sign out")');
  }

  async goto() {
    await this.page.goto('/dashboard');
  }

  async waitForLoad() {
    await this.page.waitForLoadState('networkidle');
  }

  async clickNewScan() {
    await this.newScanButton.click();
  }

  async clickUploadAPK() {
    await this.uploadAPKButton.click();
  }

  async logout() {
    await this.profileMenu.click();
    await this.logoutButton.click();
  }

  async expectDashboardLoaded() {
    await this.page.waitForURL(/\/dashboard/, { timeout: 10000 });
    await this.waitForLoad();
  }
}
