import type { Locator, Page, Response } from '@playwright/test';

export class BasePage {
  constructor(protected readonly page: Page) {}

  async navigate(path = '/'): Promise<Response | null> {
    return this.page.goto(path);
  }

  async click(locator: Locator): Promise<void> {
    await locator.click();
  }

  async fill(locator: Locator, value: string): Promise<void> {
    await locator.fill(value);
  }
}
