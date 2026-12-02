import { resolve } from 'node:path';
import dotenv from 'dotenv';
import { standardUser } from '@test-data/users';

const supportedEnvironments = ['dev', 'staging', 'prod'] as const;
type EnvironmentName = (typeof supportedEnvironments)[number];

function isEnvironmentName(value: string): value is EnvironmentName {
  return supportedEnvironments.some((environment) => environment === value);
}

const inheritedEnvironment = { ...process.env };
dotenv.config({ path: resolve(process.cwd(), '.env') });

const requestedEnvironment = process.env.TEST_ENV ?? 'dev';

if (!isEnvironmentName(requestedEnvironment)) {
  throw new Error(
    `Unsupported TEST_ENV "${requestedEnvironment}". Use one of: ${supportedEnvironments.join(', ')}`,
  );
}

const environmentName = requestedEnvironment;

const environmentValues =
  dotenv.config({ path: resolve(process.cwd(), `.env.${environmentName}`) }).parsed ?? {};

for (const [key, value] of Object.entries(environmentValues)) {
  if (!Object.hasOwn(inheritedEnvironment, key)) {
    process.env[key] = value;
  }
}

export const environment = {
  name: environmentName,
  baseURL: process.env.BASE_URL ?? 'https://www.saucedemo.com',
  apiBaseURL: process.env.API_BASE_URL ?? process.env.BASE_URL ?? 'https://www.saucedemo.com',
  sauceUsername: process.env.SAUCE_USERNAME ?? standardUser.username,
  saucePassword: process.env.SAUCE_PASSWORD ?? standardUser.password,
} as const;
