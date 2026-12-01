import { resolve } from 'node:path';

export const AUTH_FILE = resolve(process.cwd(), 'playwright', '.auth', 'user.json');
