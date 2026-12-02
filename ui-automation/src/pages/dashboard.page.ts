import type { Locator } from '@playwright/test';
import { BasePage } from '@pages/base.page';

export class DashboardPage extends BasePage {
  readonly heading: Locator;

  constructor(page: ConstructorParameters<typeof BasePage>[0]) {
    super(page);
    this.heading = page.getByText('Products', { exact: true });
  }
}
