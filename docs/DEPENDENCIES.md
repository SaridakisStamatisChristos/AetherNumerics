# Distribution and licensing boundary

The owner selected Apache-2.0 for the original AetherNumerics application. The wheel ships original source, original analytic examples and local studio assets only. The repository illustrations are original mathematical diagrams. External packages are installed as independent distributions; their original license and notice files are not relicensed.

Direct scientific dependencies NumPy and SciPy use BSD-style licensing; Pydantic, FastAPI, Starlette, Uvicorn and HTTPX2 are external distributions. Matplotlib and its fonts/native dependencies retain their own terms. FFmpeg and ffprobe are independently installed executables and are not shipped. The exact resolved transitive dependencies are platform-dependent; native qualification emits wheel hashes, installed metadata, extracted notices, asset inventories, SBOM and PyPI advisory records.

Qualification wheelhouses are CI evidence, not public release bundles. Redistribution of those wheelhouses requires review of all resolved third-party files, including BLAS, compiler runtimes and font notices. Do not treat metadata alone as a legal compatibility or binary security certification. The current application-only distribution does not assert such redistribution approval.

No network is needed for normal numerical execution. Online advisory lookup occurs only in qualification. A clean advisory result is limited to the queried versions and database.
