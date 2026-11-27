# Hybrid Automation Framework

A learning-oriented automation repository focused on building a reusable **Python API automation framework** and a sample backend for end-to-end integration checks. The repository is organized to accommodate API, UI, and shared automation work; in the inspected project snapshot, the API framework and sample backend contain the substantive implementation. UI automation and Jenkins pipeline files are not yet implemented in that snapshot.

## Goals

- Keep API tests readable and reusable instead of duplicating HTTP calls and setup.
- Separate transport, authentication, validation, configuration, and test concerns.
- Exercise realistic failure paths (authentication errors, rate limits, network failures, invalid payloads).
- Verify API behavior against schemas and, where configured, a database and Kafka event stream.
- Run tests through pytest and produce Allure-compatible result files.

## Technology stack

| Area | Technology |
|---|---|
| Language | Python (project requires Python `>=3.14`) |
| Test runner | pytest |
| HTTP | HTTPX |
| Models / request validation | Pydantic |
| Configuration | YAML + environment variables |
| JSON Schema | `jsonschema` |
| Database | SQLAlchemy; PostgreSQL driver (`psycopg[binary]`); sample backend uses SQLite |
| Sample service | FastAPI + Uvicorn |
| Messaging | Kafka via `confluent-kafka` |
| Parallel tests | pytest-xdist (development dependency) |
| Test reporting | Allure pytest adapter (`allure-pytest`) |
| Test doubles | `unittest.mock`, HTTPX `MockTransport`, reusable `MockService` |

Dependency declarations are maintained in **`api-automation/pyproject.toml`**. Do not install project dependencies from a separate `requirements.txt`.

## Repository layout

```text
hybrid-automation-framework/
├── README.md                         # Project overview, setup, architecture and test guide
├── .gitignore                        # Local secrets and generated-file exclusions
├── .editorconfig                     # Consistent editor formatting
├── api-automation/
│   ├── pyproject.toml                 # Package metadata, dependencies and pytest settings
│   ├── src/
│   │   ├── api_framework/             # Reusable API automation package
│   │   │   ├── core/                  # HTTP client and retry policy
│   │   │   ├── auth/                  # Auth strategies, login and token lifecycle
│   │   │   ├── validators/            # Request, response and JSON Schema validation
│   │   │   ├── utils/                 # Config loading, logging and sensitive-data masking
│   │   │   ├── database/              # SQLAlchemy database access and pooling
│   │   │   ├── kafka/                 # Kafka configuration, client factory, producer/consumer
│   │   │   ├── mock/                  # Reusable mocking helpers
│   │   │   └── apiEndpoints.py         # API endpoint constants/helpers
│   │   └── backend/                   # FastAPI sample service used by integration tests
│   ├── tests/
│   │   ├── api/                       # API framework unit, mock and integration tests
│   │   ├── conftest.py                # Shared fixtures and pytest CLI options
│   │   └── test_*.py                  # Root-level sample/auth tests
│   ├── test-data/
│   │   └── schemas/                    # JSON schemas used by response tests
│   ├── test_data/                     # Additional test data, where present
│   ├── scripts/                        # Local test/run helpers, where present
│   └── reports/                        # Generated pytest logs (not source-controlled)
├── ui-automation/                      # Reserved for UI automation implementation
├── shared/                             # Reserved for cross-framework utilities
├── docs/                                # Project/design documentation
└── infrastructure/                      # Reserved for CI/CD and infrastructure files
```

> The tree above describes the logical project areas. Some folders may be empty or contain only scaffolding in the current checkout; generated folders such as `.venv`, `.pytest_cache`, `allure-results`, logs, and local database files should not be committed.

## Architecture and request flow

### API test flow

```mermaid
flowchart TD
    A[pytest test / fixture] --> B[Load environment YAML]
    B --> C[Create ApiClient]
    C --> D[Prepare request: model validation + headers]
    D --> E{Auth configured?}
    E -- Yes --> F[AuthProvider / BearerAuth]
    F --> G[AuthService]
    G --> H{Token available / near expiry?}
    H -- No --> I[LoginHandler: login]
    H -- Yes, refresh token --> J[LoginHandler: refresh]
    H -- Yes, no refresh token --> I
    I --> K[TokenManager stores token + expiry]
    J --> K
    K --> L[HTTPX request]
    E -- No --> L
    L --> M{Response status}
    M -- 401 --> N[Refresh/re-login and retry once]
    N --> L
    M -- 429, eligible method --> O[Retry-After or bounded backoff]
    O --> L
    M -- Other --> P[Response checks / schema validation]
    P --> Q[Test assertions]
    Q --> R[pytest + Allure result files]
```

### Sample backend and Kafka event flow

```mermaid
sequenceDiagram
    participant T as Integration test
    participant API as FastAPI sample backend
    participant DB as DatabaseManager / SQLite
    participant K as Kafka topic
    participant C as Kafka test consumer

    T->>C: Subscribe with unique consumer group
    T->>API: POST /users with correlation ID
    API->>DB: Insert user and read created row
    DB-->>API: Created user record
    API->>K: Publish UserCreated event
    API-->>T: HTTP 201 + user payload
    K-->>C: Event with correlation ID
    C-->>T: Matching event
    T->>T: Assert event type, ID and data
```

## Installation

### Prerequisites

- Python 3.14 or newer (required by the package metadata)
- Git
- Optional for integration tests: Docker, a Kafka broker, and the sample backend
- Optional for report viewing: Allure CLI installed separately on the machine

### Create environment and install project dependencies

Run from the repository root:

```bash
cd api-automation
python3.14 -m venv .venv
source .venv/bin/activate       # macOS / Linux
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

The editable install reads dependencies and pytest configuration from `pyproject.toml` and installs the project package from `src/`.

### Configure the test environment

- QA config: `src/api_framework/config/qa.yaml`
- Staging config: `src/api_framework/config/staging.yaml`
- pytest option: `--env` (currently accepts `qa` or `staging`; default is `qa`)
- Secrets and machine-specific values should be provided through environment variables or a local `.env` file. Never commit credentials, tokens, or production secrets.

## Running tests

From `api-automation/` with the virtual environment active:

```bash
# Run the full pytest suite against QA configuration
pytest --env qa

# Run against staging configuration
pytest --env staging

# Run a focused area
pytest tests/api/test_api_client_auth.py --env qa
pytest tests/api/test_retry_policy.py --env qa
pytest tests/api/test_users_schema.py --env qa

# Run in parallel (xdist is installed in the dev extra)
pytest -n 2 --env qa
```

The pytest configuration writes Allure raw results to `allure-results/` and a test log to `reports/pytest.log`. These are generated outputs. To view an Allure report, install the Allure command-line tool separately, then run:

```bash
allure serve allure-results
```

### Tests requiring external services

The majority of unit and mock tests do not require a live database or Kafka broker. Some integration tests require services and environment configuration:

- `test_database_connection.py`: requires `DATABASE_URL`; otherwise the fixture skips the test.
- `test_kafka_consumer_integration.py`: requires the sample backend and Kafka broker to be running and reachable.
- File transfer / live API integration tests may depend on the configured external endpoint and network access.

For the Kafka-to-backend integration test, the test defaults to:

```text
SAMPLE_BACKEND_BASE_URL=http://localhost:8001
KAFKA_USERS_TOPIC=sample-users-events
```

The QA YAML contains Kafka connection settings. The sample backend uses `KAFKA_ENABLED`, `KAFKA_BOOTSTRAP_SERVERS`, and `KAFKA_USERS_TOPIC` to configure event publishing. Configure these consistently for the broker and backend environment before running the integration test. The test generates a unique correlation ID and consumer group, then validates the `UserCreated` event.

## Critical behavior and test cases covered

### Authentication and token lifecycle

- Authentication strategy selection through `AuthProvider`, including case-insensitive auth type handling and unsupported/missing/invalid configuration.
- Bearer authorization header generation and rejection of invalid or empty tokens.
- Login response converted into a `TokenManager` with access token, optional refresh token, and expiry.
- Token expiry calculation and refresh buffer: refresh before the exact expiry boundary.
- Token updates replace the access token, update refresh token when returned, and reset expiry.
- Refresh-token rotation is exercised in integration tests.
- Missing refresh token falls back to re-login.
- Login or refresh failures propagate instead of silently sending an unauthenticated request.
- A `401 Unauthorized` response triggers refresh/re-login and a single request retry; a second `401` is not retried indefinitely.
- All supported HTTP methods are covered for bearer-token behavior / unauthorized retry paths.
- Concurrent unauthorized requests are synchronized so a set of requests using the same failed token can reuse the refreshed token rather than each refreshing independently.
- Static bearer-token mode does not attempt token refresh.

### Rate limits and transient failures

- `429 Too Many Requests` retry is limited to configured methods (QA config defaults to `GET`).
- Retry count is bounded by `max_retries`.
- `Retry-After` is handled in both supported formats: delay in seconds and HTTP-date.
- When `Retry-After` is unavailable or invalid, the policy uses capped exponential backoff with jitter.
- Invalid retry policy values are rejected (negative retries, non-positive/non-finite base delay, or invalid maximum delay).
- Tests verify retry exhaustion and that `POST` is not automatically retried for `429` under the current policy.
- Client errors, timeouts, connection errors, and non-JSON responses are tested for controlled behavior; do not assume every failure is retried.

### Request / response validation and API correctness

- Request payload validation before sending, including required fields, invalid values, and strict type behavior.
- Validation is covered for `POST`, `PUT`, and `PATCH` paths.
- Response status, headers, JSON body, Pydantic model and combined response checks.
- JSON Schema tests cover a valid users response plus missing required properties, unexpected root/nested properties, and incorrect types.
- Negative API cases and mock response handling are included.

### Logging and security

- Sensitive keys such as passwords, authorization, access/refresh tokens, API keys, client secrets and selected payment/banking fields are recursively masked in nested dictionaries/lists.
- Logger rotation is tested.
- Request/response logging should use the masking utility; secrets must not be placed in committed config files.

### Mocking, database, file transfer and Kafka

- Reusable `MockService` helpers create HTTPX responses, mock methods, sequence/dynamic responses, exceptions and request assertions.
- Database tests cover required URL, pooled engine options, fetch/write operations, health checks, empty-query rejection, exception propagation and engine disposal.
- File upload and download integration tests are present.
- Kafka config validates required broker/group values and timeout values; producer/consumer construction is tested.
- Kafka producer tests cover JSON serialization, delivery failure and delivery timeout behavior.
- Kafka consumer integration validates event correlation, event type, payload and user fields after a backend `POST /users` call.

## Important implementation boundaries

- Retry policy is deliberately conservative: automatic `429` retry is method-configured and bounded. It is not a blanket retry of every HTTP error.
- Authentication retry is separate from rate-limit retry and is limited to one retry after a `401`.
- The test suite contains both unit/mock tests and live integration tests. A passing unit suite does not prove Kafka, database, or external API services are available in another environment.
- The repository is being developed incrementally. CI/CD and UI automation should be documented as implemented only after their pipeline/tests are added and verified.

## Current next steps

1. Ensure `.gitignore` excludes virtual environments, local `.env` files, generated reports/logs, caches and local databases.
2. Commit the source and README to Git.
3. Add and validate the Jenkins pipeline.
4. Expand UI automation and shared utilities as those modules are implemented.

## License

No license has been specified yet. Add a license file before distributing this project as open source.

## API request, authentication and response flow

The following visual shows the framework flow from pytest fixtures and environment configuration through request preparation, authentication/token refresh, HTTP execution, response handling, assertions, and Allure output.

![API request and authentication flow](docs/diagrams/api-request-auth-flow.png)


## API request and authentication flow

The diagram below is stored in the repository and renders inline on GitHub and in Markdown preview tools:

![API request and authentication flow](docs/diagrams/api-request-auth-flow.png)

## Framework lifecycle — end to end

```mermaid
flowchart LR
    A[Developer / CI trigger] --> B[Select environment]
    B --> C[Load YAML + environment secrets]
    C --> D[pytest collection]
    D --> E[Fixtures create clients and services]
    E --> F[Execute API / UI tests]
    F --> G{Test type}
    G --> H[API: HTTPX + ApiClient]
    G --> I[UI: Playwright runner]
    H --> J[Auth, request validation, retries]
    J --> K[Response assertions + schema checks]
    I --> L[Page objects + browser assertions]
    K --> M[Logs + Allure results]
    L --> M
    M --> N[CI publishes artifacts]
```

## Authentication and token-refresh sequence

```mermaid
sequenceDiagram
    autonumber
    participant Test as pytest test
    participant Client as ApiClient
    participant Auth as AuthService
    participant Login as LoginHandler
    participant Token as TokenManager
    participant API as Protected API

    Test->>Client: Send request
    Client->>Auth: Get valid access token
    Auth->>Token: Check token / expiry
    alt Token missing or expired
        Auth->>Login: Login or refresh
        Login-->>Auth: Token response
        Auth->>Token: Store/update tokens
    end
    Auth-->>Client: Access token
    Client->>API: Request with Bearer token
    API-->>Client: 200 response
    Client-->>Test: Response
    alt API returns 401
        Client->>Auth: Refresh or re-login
        Auth-->>Client: Updated token
        Client->>API: Retry request once
        API-->>Client: Final response
    end
```

## Transient failure and rate-limit handling

```mermaid
flowchart TD
    A[HTTP request] --> B[Receive response / exception]
    B --> C{Retryable condition?}
    C -- No --> D[Return response or raise error]
    C -- Yes --> E{Method allowed by config?}
    E -- No --> D
    E -- Yes --> F{Retry budget remains?}
    F -- No --> G[Stop retrying]
    F -- Yes --> H{Retry-After present?}
    H -- Yes --> I[Parse seconds or HTTP date]
    H -- No --> J[Calculate bounded backoff + jitter]
    I --> K[Wait]
    J --> K
    K --> A
```

## Local integration environment

```mermaid
flowchart LR
    T[pytest integration test] -->|HTTP| B[FastAPI sample backend :8001]
    B -->|SQL| DB[(SQLite / configured database)]
    B -->|UserCreated event| K[Kafka :9092]
    T -->|Subscribe / consume| K
    T -->|Assertions| R[pytest + Allure results]
```

## CI/CD pipeline — target flow

> Jenkins pipeline is the next implementation stage. This diagram describes the intended workflow; it does not claim that a Jenkinsfile is already present.

```mermaid
flowchart TD
    A[Git push / Pull Request] --> B[Jenkins webhook or SCM poll]
    B --> C[Checkout repository]
    C --> D[Create Python environment]
    D --> E[Install from api-automation/pyproject.toml]
    E --> F[Lint / static checks when configured]
    F --> G[Run pytest suite]
    G --> H{Tests passed?}
    H -- Yes --> I[Publish Allure results]
    H -- No --> J[Archive logs + test artifacts]
    I --> K[Pipeline success]
    J --> L[Pipeline failure + diagnostics]
```

## Execution and reporting

```mermaid
flowchart LR
    A[pytest command] --> B[pytest configuration]
    B --> C[Fixtures / environment selection]
    C --> D[Tests]
    D --> E[pytest-xdist workers, if enabled]
    E --> F[Allure raw result files]
    E --> G[pytest log]
    F --> H[Allure report generation]
    G --> I[Debug / failure analysis]
    H --> I
```

## Current implementation status

- **Implemented in the current project snapshot:** API client and authentication/token handling, request/response validation, JSON Schema checks, retry/rate-limit handling, logging and sensitive-data masking, mocks, database/Kafka integration components, sample backend, and pytest/Allure test configuration.
- **Scaffold / planned:** UI automation implementation and Jenkins CI/CD pipeline. The CI/CD diagram above is a target design until the pipeline is added and executed.
- **Local-only:** `.env`, virtual environments, databases, logs, caches, and generated Allure output should remain untracked.
