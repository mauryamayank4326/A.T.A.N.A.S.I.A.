
# Development Guide

## Requirements and Setup

Use Python 3.10 through 3.13. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
cp .env.example .env
```

Settings use the `MAURYA_` prefix. The example file provides development
defaults. See [Troubleshooting](TROUBLESHOOTING.md) for the behavior of the
blank optional Shodan-key setting.

## Development Server

```bash
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`; its health endpoint is
`http://127.0.0.1:8000/api/v1/health`.

## Quality Checks

Run these commands from the repository root:

```bash
ruff check app tests
python -m compileall -q app tests
pytest -v
```

To format application and test code after making changes, run
`ruff format app tests`.

## Testing Guidelines

- Mock external HTTP providers; do not make real provider requests in tests.
- Use temporary SQLite databases and isolate database fixtures.
- Cover transaction rollback, timeout, cancellation, and validation behavior.

## Contribution Workflow

1. Create a feature branch.
2. Make a focused change.
3. Add or update tests.
4. Run the quality checks above.
5. Review the Git diff.
6. Open a pull request and resolve CI failures before merging.
