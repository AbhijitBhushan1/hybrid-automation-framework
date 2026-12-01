import { mkdir } from 'node:fs/promises';
import { dirname } from 'node:path';
import { AUTH_FILE } from '@config/constants';
import { environment } from '@config/environment';
import { test as setup, expect } from '@fixtures/test.fixture';
import { logger } from '@utils/logger';

setup.use({
  storageState: {
    cookies: [],
    origins: [],
  },
});

setup('authenticate with the demo account', async ({ page, loginPage }) => {
  await loginPage.open();
  await loginPage.login(environment.sauceUsername, environment.saucePassword);
  await expect(page.getByText('Products', { exact: true })).toBeVisible();

  await mkdir(dirname(AUTH_FILE), { recursive: true });
  await page.context().storageState({ path: AUTH_FILE });
  logger.info('Saved authenticated browser state for the UI project.');
});
