export const logger = {
  info(message: string): void {
    console.info(`[INFO] ${message}`);
  },
  error(message: string): void {
    console.error(`[ERROR] ${message}`);
  },
};
