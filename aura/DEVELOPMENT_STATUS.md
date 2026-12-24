# AURA test branch repair

Based on test commit 52ca08d22b963a5b58ee6720f05b5c568b740b01. Use the full ZIP in a fresh directory or merge the changes ZIP into a local checkout of that commit. Preserve local configuration. The full ZIP excludes real environment files and nested source archives.

## Windows PowerShell

From the extracted aura folder run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-memory.txt
python -m playwright install chromium
python -m uvicorn test_site.app:app --host 127.0.0.1 --port 8001
```

Open a second terminal in aura and run

```powershell
.\.venv\Scripts\Activate.ps1
python -m pytest -q backend/tests
```

If Chromium installation failed, set the following in the second terminal **before** running tests. Adjust the path to an existing trusted Chrome executable.

```powershell
$env:AURA_CHROMIUM_PATH = "C:\Program Files\Google\Chrome\Application\chrome.exe"
```

For all tests create a disposable PostgreSQL database named aura_test and configure local PostgreSQL authentication. For a demo use a separate empty database named aura. Replace URLs with your own connection settings. Keep credentials private.

```powershell
$env:AURA_TEST_DATABASE_URL = "postgresql://localhost/aura_test"
python -m pytest -q backend/tests
$env:AURA_DATABASE_URL = "postgresql://localhost/aura"
python demo_memory.py migrate
python demo_memory.py run demo-001
python demo_memory.py inspect demo-001
python demo_memory.py run demo-001
```

The demo deliberately uses the deterministic hybrid planner with Ollama disabled. The normal runtime retains the branch's Ollama integration. With AURA_DATABASE_URL set, the local store workflow reserves actions before dispatch, verifies the result and appends a checkpoint. An existing task ID stops before replay. Inspect interrupted actions manually. Automatic recovery and general LLM completion are still pending. Never use real sensitive data in the fixture or the memory database. Unset AURA_DATABASE_URL before running baseline tests.

## Validation

Linux, Python 3.12, real headless Chromium and PostgreSQL 16.2. The clean branch passed 19 tests after Chromium became available. The merged suite includes a live three-action run, version 7 checkpoint, version 8 completion and replay prevention. Seven tests skip without a test database. Windows and a live Ollama model were not tested.
Final run on this build with the browser override and test database enabled passed all 34 tests with one dependency warning.
