import { test, expect } from '@fixtures/test.fixture';

test(
  'the demo application homepage is healthy',
  { tag: ['@smoke', '@regression'] },
  async ({ apiClient }) => {
    const response = await apiClient.get('/');

    expect(response.ok()).toBeTruthy();
    expect(await response.text()).toContain('Swag Labs');
  },
);
