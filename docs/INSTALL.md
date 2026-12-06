# Install and run

Python 3.11 or 3.12 is the initial supported target; native-platform qualification is tracked in Actions. From the repository root:

- Ubuntu: `bash scripts/install.sh` then `bash scripts/numerics.sh serve`.
- Windows PowerShell: `./scripts/install.ps1` then `./scripts/numerics.ps1 serve`.
- SDK only: `python -m pip install .`.
- Studio: `python -m pip install ".[studio]"`.

Open http://127.0.0.1:8777. All assets and calculations are local. The online install explicitly resolves Python packages; thereafter computation does not need Internet. An offline wheelhouse from the matching OS and Python version can be installed with `bash scripts/install.sh --offline WHEELHOUSE requirements.lock` or `./scripts/install.ps1 -Wheelhouse WHEELHOUSE -Lockfile requirements.lock`. Verify wheel hashes. FFmpeg and ffprobe are optional external executables for H.264 export, not bundled. The venv can be removed without deleting projects or results.
To uninstall, stop the studio and remove only the environment directory (default `.venv`), not the repository, workspace, project files or exported results. Qualification explicitly tests removal of a disposable installed environment while preserving its project and result bundle. Use a matching OS/Python wheelhouse, never mix native wheels from different platforms.

Explicit online wheelhouse preparation (matching native Python): install `build==1.2.2.post1`, then run `python scripts/prepare_wheelhouse.py prepared`. This creates `prepared/wheelhouse`, `requirements.lock` and `wheelhouse.json` in a new directory. Pass these to the offline installer. The default online installer resolves binary distributions explicitly; it refuses unsupported Python and does not fall back to compiling third-party dependencies from source. The offline installer checks wheel hashes and uses no package index. The qualification workflow exercises the same wheelhouse preparation script.
