
"""Docker health check for the M.A.U.R.Y.A. API."""

import os
import sys
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def main() -> int:
    port = os.getenv("PORT", "8000")
    api_prefix = os.getenv("MAURYA_API_PREFIX", "/api/v1").rstrip("/")
    health_url = f"http://127.0.0.1:{port}{api_prefix}/health"

    try:
        with urlopen(health_url, timeout=4) as response:
            if 200 <= response.status < 300:
                return 0

            return 1

    except (HTTPError, URLError, TimeoutError, OSError):
        return 1


if __name__ == "__main__":
    sys.exit(main())
