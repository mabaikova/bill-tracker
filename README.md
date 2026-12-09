# Bill Tracker
[![CI](https://github.com/mabaikova/bill-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/mabaikova/bill-tracker/actions/workflows/ci.yml)

A personal finance application for importing, categorizing,
and analyzing financial transactions.

Supports both a command-line interface (CLI) and a REST API
built with FastAPI. Both interfaces share a common service
layer and SQLite database.


## Features

- CSV import with data cleaning and validation
- Automatic rule-based transaction categorization
- Custom category and keyword management
- SQLite transaction storage
- Duplicate transaction detection and handling
- Transaction viewing, deletion, and date filtering
- Spending summaries by category
- Automatic recategorization when category rules change
- Command-line interface (CLI) and REST API
- Interactive API documentation with Swagger UI
- 71 automated unit and integration tests
- Continuous integration with GitHub Actions


## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python | Core application logic |
| pandas | Data processing |
| SQLite / SQL | Database storage and queries |
| FastAPI | REST API development |
| Pydantic | Data validation and API models |
| Uvicorn | ASGI server |
| pytest | Automated testing |
| Ruff | Linting and formatting |
| Git / GitHub | Version control and repository hosting |
| GitHub Actions | Continuous integration |


## Installation

### Prerequisites

- Python 3.14
- Git

Tkinter is required for the CLI file selection dialog and may
require separate installation on some Linux distributions.

### Setup

Clone the repository:

```bash
git clone https://github.com/mabaikova/bill-tracker.git
cd bill-tracker
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment:

Windows (PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source .venv/bin/activate
```

Install the application dependencies:

```bash
python -m pip install -r requirements.txt
```


## Usage

### Command-Line Interface

Run the application from the project root:

```bash
python src/main.py
```

The main menu provides options to import transactions, view
and delete transactions, manage categorization rules, and
generate spending summaries.

### REST API

Start the API server from the project root:

```bash
python -m uvicorn api:app --app-dir src
```

The API is available at:

- Base URL: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI schema: http://127.0.0.1:8000/openapi.json

### CSV Format

Transaction files must contain the following columns:

| Column | Description |
| --- | --- |
| `date` | Transaction date (YYYY-MM-DD) |
| `description` | Transaction description |
| `amount` | Signed transaction amount |

Negative amounts represent expenses, and positive amounts
represent incoming funds.

Spending summaries aggregate negative transaction amounts
and exclude positive amounts.

Example:

```csv
date,description,amount
2026-10-01,HEB,-82.47
2026-10-02,Netflix,-17.99
2026-10-03,Shell,-42.15
2026-10-04,Amazon,-31.50
2026-10-05,Paycheck,1250.00
```

A sample CSV file is available at
[`data/sample_transactions.csv`](data/sample_transactions.csv).

The database and default category configuration are initialized
automatically when the application starts, if they do not
already exist.


## Architecture

The application separates user interfaces, business logic,
data processing, and database operations into dedicated
modules.

The CLI and REST API use a shared service layer to avoid
duplicating business logic. Transaction processing,
categorization, and database operations are handled by
dedicated modules.

Both interfaces use a common initialization module to
configure the database and category rules.

### Project Structure

```text
bill-tracker/
├── .github/
│   └── workflows/
│       └── ci.yml
├── config/
│   └── category_rules.json
├── data/
│   └── sample_transactions.csv
├── src/
│   ├── api.py
│   ├── categories.py
│   ├── database.py
│   ├── initialization.py
│   ├── main.py
│   ├── menus.py
│   ├── models.py
│   ├── services.py
│   ├── transactions.py
│   └── utils.py
├── tests/
│   ├── test_api.py
│   ├── test_categories.py
│   ├── test_database.py
│   └── test_transactions.py
├── .gitignore
├── pyproject.toml
├── README.md
├── requirements.txt
└── requirements-dev.txt
```

### Module Responsibilities

| Module | Responsibility |
| --- | --- |
| `main.py` | CLI entry point |
| `menus.py` | CLI menus and user interaction |
| `api.py` | REST API endpoints |
| `models.py` | Pydantic request and response models |
| `services.py` | Shared business logic |
| `transactions.py` | CSV loading, validation, and cleaning |
| `categories.py` | Categorization and rule management |
| `database.py` | SQLite operations and SQL queries |
| `initialization.py` | Application initialization |
| `utils.py` | Shared utility functions |


## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/` | API information |
| GET | `/health` | API health check |
| GET | `/transactions` | Retrieve transactions with optional date filtering |
| POST | `/transactions/import` | Import transactions from a CSV file |
| DELETE | `/transactions/{transaction_id}` | Delete a transaction |
| GET | `/spending-summary` | Retrieve spending totals by category |
| GET | `/categories` | Retrieve categories and keywords |
| POST | `/categories` | Create a category |
| PATCH | `/categories/{category_name}` | Rename a category |
| DELETE | `/categories/{category_name}` | Delete a category |
| POST | `/categories/{category_name}/keywords` | Add a categorization keyword |
| DELETE | `/categories/{category_name}/keywords/{keyword_name}` | Remove a categorization keyword |

Interactive API documentation, including request parameters,
response schemas, and status codes, is available through
Swagger UI at `/docs`.

The API is intended for local use and does not implement
authentication or authorization.


## Testing

Install the development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Run the test suite:

```bash
python -m pytest -v
```

The test suite consists of 71 automated tests covering
transaction processing, categorization, database operations,
and REST API endpoints.

| Test Module | Tests |
| --- | ---: |
| `test_categories.py` | 4 |
| `test_transactions.py` | 7 |
| `test_database.py` | 19 |
| `test_api.py` | 41 |
| **Total** | **71** |

Database and API tests use temporary databases and
configuration files to isolate test data from application data.


## Code Quality

Run linting checks:

```bash
python -m ruff check src tests
```

Check code formatting:

```bash
python -m ruff format --check src tests
```

Apply formatting:

```bash
python -m ruff format src tests
```


## Continuous Integration

GitHub Actions runs the following checks on pushes and
pull requests:

- Dependency installation
- Ruff linting
- Ruff formatting validation
- pytest test suite

The CI workflow runs on Ubuntu with Python 3.14 and is
defined in [`.github/workflows/ci.yml`](.github/workflows/ci.yml).
