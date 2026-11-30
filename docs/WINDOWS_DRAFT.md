# Windows draft

Status: **NOT_READY_FOR_WINDOWS_TRIAL**. Native Windows execution: **NOT_RUN**.

This branch adds portable file names, locks, and process checks to the existing GerbRev CLI. It does not qualify a Windows run, and it does not change the macOS command `./u05`.

## Setup

Use the same pinned packages as `requirements.lock` and `contracts/gerber_u05/runtime.json`:

| Package | Version |
|---|---|
| gerbonara | 1.6.3 |
| shapely | 2.1.2 |
| numpy | 2.5.4 |
| matplotlib | 3.10.9 |
| GEOS | 3.13.1 |

Create a workspace directory outside the Gerber input, with at least 5 GiB free. Point `GERBER_U05_WORKSPACE` at that directory. Do not rely on `PCB_CLEANUP_WORKSPACE`; this package does not use the macOS portable-package marker.

## Run, status, and reopen

From the repository root in `cmd`:

```bat
set GERBER_U05_WORKSPACE=D:\gerbrev-workspace
u05.cmd --help
u05.cmd C:\inputs\board.gbr --workspace D:\gerbrev-workspace
```

`u05.cmd` checks the pinned runtime, then runs `python -m src.gerber_u05.run`. It does not install packages. A failed pin check exits before the job starts.

There is no separate status subcommand. Reopen a saved job by reading its directory under the workspace, or by running `u05-view` from a Python environment that can import this package. The offline viewer script `u05-view` is a POSIX shell script and is not a Windows executable.

## Known limits

- No Windows machine has run this draft.
- Directory fsync for a shared copper publication context is not part of this package.
- Logical artifact ids remain `kind:hash`. Files are stored as `kind--hash`.
- Without `ps`, a missing process is not reported live. A live process is recorded with `start` null because Windows does not supply the macOS `lstart` field.
