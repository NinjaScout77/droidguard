import { Page, Locator } from '@playwright/test';

export class ScanPage {
  readonly page: Page;
  readonly apkSelect: Locator;
  readonly deviceSelect: Locator;
  readonly autonomyLevelSelect: Locator;
  readonly startScanButton: Locator;
  readonly pauseButton: Locator;
  readonly cancelButton: Locator;
  readonly progressBar: Locator;
  readonly currentPhase: Locator;
  readonly findingsList: Locator;
  readonly scanStatus: Locator;

  constructor(page: Page) {
    this.page = page;
    this.apkSelect = page.locator('select[name="apk"], select[name="apk_id"]');
    this.deviceSelect = page.locator('select[name="device"], select[name="device_id"]');
    this.autonomyLevelSelect = page.locator('select[name="autonomy"], select[name="autonomy_level"]');
    this.startScanButton = page.locator('button:has-text("Start Scan"), button:has-text("Begin")');
    this.pauseButton = page.locator('button:has-text("Pause")');
    this.cancelButton = page.locator('button:has-text("Cancel")');
    this.progressBar = page.locator('[data-testid="progress-bar"], .progress-bar');
    this.currentPhase = page.locator('[data-testid="current-phase"], .phase-indicator');
    this.findingsList = page.locator('[data-testid="findings-list"], .findings');
    this.scanStatus = page.locator('[data-testid="scan-status"], .status');
  }

  async goto() {
    await this.page.goto('/scans/new');
  }

  async gotoScan(scanId: string) {
    await this.page.goto(`/scans/${scanId}`);
  }

  async createScan(apkId: string, deviceId: string, autonomyLevel = 'supervised') {
    await this.apkSelect.selectOption(apkId);
    await this.deviceSelect.selectOption(deviceId);
    await this.autonomyLevelSelect.selectOption(autonomyLevel);
    await this.startScanButton.click();
  }

  async pauseScan() {
    await this.pauseButton.click();
  }

  async cancelScan() {
    await this.cancelButton.click();
  }

  async waitForPhase(phaseName: string, timeout = 60000) {
    await this.page.waitForSelector(`text=${phaseName}`, { timeout });
  }

  async waitForCompletion(timeout = 120000) {
    await this.page.waitForSelector('text=Completed', { timeout });
  }

  async getFindings(): Promise<string[]> {
    await this.findingsList.waitFor({ state: 'visible' });
    const items = await this.findingsList.locator('[data-testid="finding-item"], .finding').all();
    return Promise.all(items.map((item) => item.textContent().then((text) => text || '')));
  }
}
