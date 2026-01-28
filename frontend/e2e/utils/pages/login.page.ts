import { Page, Locator } from '@playwright/test';

export class LoginPage {
  readonly page: Page;
  readonly emailInput: Locator;
  readonly passwordInput: Locator;
  readonly loginButton: Locator;
  readonly registerLink: Locator;
  readonly errorMessage: Locator;

  constructor(page: Page) {
    this.page = page;
    this.emailInput = page.locator('input[name="email"], input[type="email"]');
    this.passwordInput = page.locator('input[name="password"], input[type="password"]');
    this.loginButton = page.locator('button[type="submit"], button:has-text("Login"), button:has-text("Sign in")');
    this.registerLink = page.locator('a:has-text("Register"), a:has-text("Sign up")');
    this.errorMessage = page.locator('[data-testid="error-message"], .error, .alert-error');
  }

  async goto() {
    await this.page.goto('/login');
  }

  async login(email: string, password: string) {
    await this.emailInput.fill(email);
    await this.passwordInput.fill(password);
    await this.loginButton.click();
  }

  async expectError(message?: string) {
    await this.errorMessage.waitFor({ state: 'visible', timeout: 5000 });
    if (message) {
      await this.page.waitForSelector(`:has-text("${message}")`);
    }
  }

  async expectLoggedIn() {
    // Wait for redirect away from login page
    await this.page.waitForURL(/\/(dashboard|home)/, { timeout: 10000 });
  }

  async clickRegister() {
    await this.registerLink.click();
  }
}
