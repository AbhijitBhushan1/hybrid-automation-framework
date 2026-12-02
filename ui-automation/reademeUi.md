# UI Automation Framework

Playwright end-to-end automation framework built with TypeScript. It separates test specs from page objects, fixtures, configuration, test data, and shared utilities. The project includes UI login coverage, an API health check, reusable authentication state, and CI/reporting configuration.

## Goals

- Keep UI tests readable by putting page behavior in Page Object Models (POMs).
- Inject page objects and the API helper through typed Playwright fixtures.
- Support `dev`, `staging`, and `prod` environment configuration with dotenv.
- Reuse authenticated browser state for authenticated UI tests.
- Use Playwright's resilient, user-facing locators and automatic waiting.
- Collect actionable failure artifacts and run the framework in CI.

## Technology stack

| Area                    | Technology                                               |
| ----------------------- | -------------------------------------------------------- |
| Language                | TypeScript with strict mode                              |
| Browser and API testing | `@playwright/test`                                       |
| Environment variables   | `dotenv`                                                 |
| Linting                 | ESLint, `@typescript-eslint`, `eslint-plugin-playwright` |
| Formatting              | Prettier                                                 |
| CI                      | GitHub Actions                                           |
| Demo application        | SauceDemo (`https://www.saucedemo.com`)                  |

Dependencies and npm scripts are defined in [`package.json`](package.json); TypeScript aliases and strict compiler options are defined in [`tsconfig.json`](tsconfig.json).

## Project structure

```text
ui-automation/
├── .github/workflows/playwright.yml   # CI workflow definition
├── src/
│   ├── config/
│   │   ├── constants.ts               # Auth-state file path
│   │   └── environment.ts              # dotenv loading and validated environment
│   ├── fixtures/test.fixture.ts        # Injected POM and API fixtures
│   ├── pages/
│   │   ├── base.page.ts                # Shared navigation and locator actions
│   │   ├── login.page.ts               # Login page actions
│   │   └── dashboard.page.ts           # Product/dashboard locators
│   ├── test-data/
│   │   ├── users.ts                    # Demo user data
│   │   └── data-generator.ts           # Unique test data helper
│   └── utils/
│       ├── api-client.ts               # APIRequestContext wrapper
│       └── logger.ts                   # Small application logger
├── tests/
│   ├── auth.setup.ts                   # Login once and save storage state
│   ├── ui/login.spec.ts                # Guest-to-authenticated login flow
│   └── api/health.spec.ts              # Demo homepage API health check
├── .env.example                        # Example environment variables
├── .eslintrc.json                      # ESLint configuration
├── .prettierrc                         # Prettier configuration
├── package.json                        # Dependencies and commands
├── package-lock.json                   # Reproducible dependency lock
├── playwright.config.ts                # Projects, reporters and browser options
└── tsconfig.json                       # Strict TypeScript and path aliases
```

Generated browser state, test results, reports, and local environment files are excluded through `.gitignore`.

## Framework flow

```mermaid
flowchart TD
    CMD["npm script / Playwright CLI"] --> CONFIG["playwright.config.ts"]
    CONFIG --> ENV["src/config/environment.ts"]
    ENV --> DOTENV[".env + .env.<environment>"]
    CONFIG --> SETUP["setup project"]
    SETUP --> AUTH["tests/auth.setup.ts"]
    AUTH --> FIXTURES["src/fixtures/test.fixture.ts"]
    FIXTURES --> LOGIN["src/pages/login.page.ts"]
    LOGIN --> SAUCE["SauceDemo"]
    AUTH --> STATE["playwright/.auth/user.json"]
    CONFIG --> UIPROJECT["UI project (depends on setup)"]
    STATE --> UIPROJECT
    UIPROJECT --> UITEST["tests/ui/login.spec.ts"]
    UITEST --> POMS["LoginPage + DashboardPage"]
    POMS --> SAUCE
    CONFIG --> APIPROJECT["API project"]
    APIPROJECT --> APITEST["tests/api/health.spec.ts"]
    APITEST --> APICLIENT["src/utils/api-client.ts"]
    APICLIENT --> SAUCE
    CONFIG --> OUTPUT["HTML report, traces, screenshots, videos"]
    OUTPUT --> CI["GitHub Actions artifact upload"]
```

### Page objects and fixtures

`BasePage` provides common navigation and locator interactions. Feature page classes extend it and use Playwright user-facing locators such as placeholders, roles, and text. Tests import `test` and `expect` from `src/fixtures/test.fixture.ts`; the fixture creates `LoginPage`, `DashboardPage`, and `ApiClient` for each test, so specs do not construct page objects themselves.

### Authentication and storage state

The Playwright `setup` project runs `tests/auth.setup.ts` before the UI project. Setup starts with an empty storage state, signs in using the configured demo credentials, verifies the Products page, and saves the browser context state to `playwright/.auth/user.json`.

Playwright storage state captures browser authentication state (cookies and applicable local storage) as a JSON file. The UI project uses that file by default, allowing authenticated specs to start signed in without repeating the login flow. The sample `login.spec.ts` intentionally overrides storage state with an empty state because it verifies the login journey itself. The API project also uses empty storage state; its request fixture is independent of browser authentication.

The saved state is local to the test run and is ignored by Git. It is not a permanent session store: rerun setup to refresh it, and do not commit it. The default credentials are for the public SauceDemo sample app; provide different credentials through environment variables when targeting another environment.

### Environment configuration

`src/config/environment.ts` supports `dev`, `staging`, and `prod`:

1. Loads `.env` if present.
2. Uses `TEST_ENV` to select an environment (defaults to `dev`).
3. Loads `.env.dev`, `.env.staging`, or `.env.prod` as applicable.
4. Preserves variables already provided by the shell/CI environment.

The base URL defaults to SauceDemo. `API_BASE_URL` defaults to `BASE_URL` if not set. See [`.env.example`](.env.example). To select staging from the shell:

```bash
TEST_ENV=staging npm run test:headless
```

Use CI secret settings or a local ignored `.env` file for credentials; never commit secrets.

## Installation

From the repository root:

```bash
cd ui-automation
npm ci
npx playwright install chromium
```

On Linux CI, install system dependencies with:

```bash
npx playwright install --with-deps chromium
```

To create a local environment file, copy `.env.example` to `.env` if you do not already have one. The example uses SauceDemo's public demo account; no private credentials are required for the sample tests.

## Running tests

Run commands from `ui-automation/`:

```bash
# Headless full suite (includes auth setup, UI, and API projects)
npm run test:headless

# Interactive Playwright runner
npm run test:ui

# Run with a visible browser
npm run test:headed

# Run smoke or regression tagged tests
npm run test:smoke
npm run test:regression

# Run a single project
npm run test:ui-tests
npm run test:api
```

The sample tests carry both `@smoke` and `@regression` tags. The UI login spec explicitly clears saved auth state to exercise login; the setup project still creates reusable state for other authenticated UI specs.

## Reporting, traces, and CI

- Playwright writes an HTML report to `playwright-report/`; open it with `npm run report`.
- Traces and screenshots are retained on test failure; video is retained on failure as configured in `playwright.config.ts`.
- CI installs dependencies with `npm ci`, installs Chromium, runs lint and tests, then uploads the report and test-results folders as an artifact.
- Run local quality checks with `npm run lint`, `npx tsc --noEmit`, and `npm run format:check`.

The workflow file is located at `.github/workflows/playwright.yml` within this folder, as required by the folder-scoped project layout. GitHub Actions only auto-discovers workflows from the repository-root `.github/workflows/`; in this monorepo, copy or move the workflow there if it should trigger automatically.
