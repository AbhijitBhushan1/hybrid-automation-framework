import { environment } from '@config/environment';
import { test, expect } from '@fixtures/test.fixture';

test.use({
  storageState: {
    cookies: [],
    origins: [],
  },
});

test(
  'a standard user can log in and see the product list',
  { tag: ['@smoke', '@regression'] },
  async ({ loginPage, dashboardPage }) => {
    await loginPage.open();
    await loginPage.login(environment.sauceUsername, environment.saucePassword);

    await expect(dashboardPage.heading).toBeVisible();
  },
);
