"""In-memory stores for the demo.

Uploads, jobs and results live for the lifetime of the process. Restarting
the server clears them, which is the intended behaviour for a demo.
"""

UPLOADS: dict[str, dict] = {}
JOBS: dict[str, dict] = {}
RESULTS: dict[str, dict] = {}
