import { test as base, expect } from '@playwright/test';
import { DashboardPage } from '@pages/dashboard.page';
import { LoginPage } from '@pages/login.page';
import { ApiClient } from '@utils/api-client';

type TestFixtures = {
  apiClient: ApiClient;
  dashboardPage: DashboardPage;
  loginPage: LoginPage;
};

export const test = base.extend<TestFixtures>({
  apiClient: async ({ request }, use) => {
    await use(new ApiClient(request));
  },
  dashboardPage: async ({ page }, use) => {
    await use(new DashboardPage(page));
  },
  loginPage: async ({ page }, use) => {
    await use(new LoginPage(page));
  },
});

export { expect };
