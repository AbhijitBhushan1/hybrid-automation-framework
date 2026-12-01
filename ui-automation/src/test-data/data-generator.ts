import { randomUUID } from 'node:crypto';

export function createUniqueEmail(prefix = 'qa'): string {
  return `${prefix}-${randomUUID()}@example.test`;
}
