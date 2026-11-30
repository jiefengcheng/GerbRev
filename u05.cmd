@echo off
rem Windows draft launcher for the existing GerbRev CLI. Not a Windows trial.
setlocal
cd /d "%~dp0"
if "%GERBER_U05_WORKSPACE%"=="" (
  echo GERBER_U05_EXPLICIT_WORKSPACE_REQUIRED 1>&2
  exit /b 2
)
py -3 -B -c "import json; from pathlib import Path; from src.platform_binding import check_runtime; pinned=json.loads(Path('contracts/gerber_u05/runtime.json').read_text()); proof=check_runtime(pinned['packages'], expected_geos=pinned['geos']); raise SystemExit(0 if proof['passed'] else 'RUNTIME_PIN_MISMATCH: '+','.join(proof['mismatches']))"
if errorlevel 1 exit /b %ERRORLEVEL%
py -3 -B -m src.gerber_u05.run %*
exit /b %ERRORLEVEL%
