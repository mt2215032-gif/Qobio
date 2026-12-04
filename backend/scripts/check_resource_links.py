"""Checks that every learning-resource URL in the reference data still resolves.

Reads URLs straight from db/sql/002_reference_data.sql (no database needed),
sends a HEAD request (falling back to GET) to each and prints a report.
Run it before each release and whenever the seed data changes:

    python scripts/check_resource_links.py [--timeout 10]

Exit code 1 if any link fails. Needs outbound internet access.
"""

import argparse
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SEED = Path(__file__).resolve().parents[1] / "db" / "sql" / "002_reference_data.sql"
URL_RE = re.compile(r"'(https://[^']+)'")


def check(url: str, timeout: float) -> tuple[str, str]:
    for method in ("HEAD", "GET"):
        request = urllib.request.Request(url, method=method, headers={"User-Agent": "qubico-link-check/1.0"})  # noqa: S310
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - https URLs from our own seed file
                return url, f"ok {response.status}"
        except urllib.error.HTTPError as exc:
            if method == "HEAD" and exc.code in (403, 405):
                continue  # some sites refuse HEAD
            return url, f"FAIL http {exc.code}"
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return url, f"FAIL {type(exc).__name__}: {getattr(exc, 'reason', exc)}"
    return url, "FAIL"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeout", type=float, default=10.0)
    args = parser.parse_args()
    urls = sorted(set(URL_RE.findall(SEED.read_text(encoding="utf-8"))))
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda u: check(u, args.timeout), urls))
    for url, status in results:
        print(f"{status:<40} {url}")
    failed = [u for u, s in results if s.startswith("FAIL")]
    print(f"\n{len(urls) - len(failed)}/{len(urls)} links OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
