# Estuary
 
Estuary is a Python data ingestion app built around pluggable sources. Each source knows how to fetch raw data from one place and turn it into a common `Reading`, which is then stored in SQLite. Adding a new integration is designed to be easy.
 
## Status
 
1. Week 1 (foundation): done. Tooling, readings table, the `Source` protocol and a fake source, with CI passing.
2. Week 2 (make it real): in progress. A shared HTTP layer and Oura sources for daily readiness and daily sleep are written and tested without the network. The runner and the single ingest command are still to come.
## Requirements
 
1. Python 3.11 or newer.
2. Git.
3. On Debian based systems (Raspberry Pi OS, Ubuntu), the venv package: `sudo apt install python3-full python3-venv`.
CI runs the tests on Python 3.11 and 3.14.
 
## Quick start
 
Run these from the project root, the folder that contains `pyproject.toml`.
 
1. Create a virtual environment (once per clone):
```
python3 -m venv .venv
```
 
2. Activate it (every new terminal):
```
source .venv/bin/activate
```
 
On Windows PowerShell the command is `.venv\Scripts\Activate.ps1`.
 
3. Confirm the environment is really active:
```
which python
```
 
The path must end in `estuary/.venv/bin/python`. If it shows `/usr/bin/python`, the environment is not active, and installing packages will fail or go to the wrong place.
 
4. Install the project with its development tools (once, and again whenever dependencies change):
```
python -m pip install -e ".[dev]"
```
 
5. Leave the environment when you are done:
```
deactivate
```
 
## Running the tests and checks
 
Always call the tools through `python -m` so they run inside the active environment.
 
Tests:
 
```
python -m pytest
```
 
Lint:
 
```
python -m ruff check .
```
 
Type checks:
 
```
python -m mypy .
```
 
All three in one go, stopping at the first failure:
 
```
python -m ruff check . && python -m mypy . && python -m pytest
```
 
The same three checks run in GitHub Actions on every push. Tests never call a real API. HTTP is faked with `httpx.MockTransport`, and sample responses live in `tests/fixtures/`.
 
## Configuration
 
Settings come from environment variables, optionally loaded from a `.env` file in the project root. Real environment variables win over the file.
 
1. `OURA_ACCESS_TOKEN`: required. The OAuth access token used to call the Oura API.
2. `OURA_CLIENT_ID` and `OURA_CLIENT_SECRET`: optional for now. They will be needed for automatic token refresh.
3. `ESTUARY_DB_PATH`: optional. Where the SQLite file lives. Defaults to `estuary.db`.
Setup:
 
1. Copy `.env.example` to `.env` and fill in your values.
2. Never commit `.env`. It is listed in `.gitignore`, and `git status` should never show it.
3. Never paste a token or secret into an issue, a chat or a commit message. If one leaks, regenerate it in the Oura developer portal straight away.
Oura uses OAuth2 and personal access tokens no longer exist. The Bruno collection in this repo can run the OAuth flow and give you an access token. Its client secret is stored by Bruno locally and is not in the files. Access tokens expire, so repeat the Bruno step and update `.env` when the API starts returning HTTP 401.
 
## How it fits together
 
All code lives in `src/estuary/`.
 
1. `models.py`: the `Reading` dataclass (source, metric, timestamp, value). Timestamps must be timezone aware and are stored in UTC.
2. `errors.py`: every deliberate error inherits from `EstuaryError`, with `ParseError`, `FetchError`, `ConfigError` and `UnknownSourceError`.
3. `settings.py`: loads configuration and keeps secrets out of printed output.
4. `sources/base.py`: the `Source` protocol and the `BaseSource` abstract class. It defines the fixed sequence of fetching raw records, parsing each into a `Reading`, and filtering by the `since` timestamp.
5. `sources/registry.py`: the `@register` decorator and lookup by source name.
6. `sources/http.py`: `HttpSource`, the middle layer. It sends the request with a timeout, retries temporary failures with growing delays, checks the status, and decodes the JSON. Children only supply `build_request`, `extract_records` and `parse`, and may override `build_headers`.
7. `sources/oura.py`: `OuraSource` plus `OuraReadinessSource` and `OuraSleepSource`. Each daily document is split into one record per metric, so every metric becomes exactly one `Reading`.
8. `sources/fake.py`: a fake source used for tests and examples.
Metrics currently collected from Oura: `readiness_score`, `readiness_temperature_deviation`, `readiness_temperature_trend_deviation` and `sleep_score`.
 
## Adding a new source
 
1. Create a module in `src/estuary/sources/`.
2. For an HTTP API, subclass `HttpSource` and implement `build_request`, `extract_records` and `parse`. Override `build_headers` if the API needs authentication.
3. Set a unique `name` and decorate the class with `@register`.
4. Import the module in `src/estuary/sources/__init__.py` so the decorator runs.
5. Save a sample response in `tests/fixtures/` with anything personal removed.
6. Write tests using `httpx.MockTransport`: a good response, a malformed payload, a server error that recovers on retry, and a server error that never recovers.
## Troubleshooting
 
1. `error: externally-managed-environment`: you ran the system pip. Activate `.venv` and use `python -m pip`.
2. `No module named ruff` (or mypy, pytest): the wrong Python is running. Activate `.venv` and check `which python`.
3. mypy says it cannot find pytest: the wrong mypy ran. Use `python -m mypy .`.
4. `Package 'estuary' requires a different Python`: your Python is older than `requires-python` in `pyproject.toml`.
5. `Author identity unknown` when committing: set `git config --global user.name` and `git config --global user.email`.
6. HTTP 401 from Oura: the access token is missing or expired. Get a new one through Bruno.
 