"""Report how a Supabase project signs its access tokens.

Usage: python scripts/check_jwt_mode.py https://<ref>.supabase.co
   or: SUPABASE_URL=... python scripts/check_jwt_mode.py

The JWKS endpoint is public. If it lists asymmetric keys (ES256/RS256), the
backend verifies tokens with them and SUPABASE_JWT_SECRET stays unset. If it
lists none, the project still signs with the legacy shared HS256 secret: either
rotate to signing keys (Dashboard -> Project Settings -> JWT Keys) or set
SUPABASE_JWT_SECRET to the legacy secret.
"""

import json
import os
import sys
import urllib.error
import urllib.request


def main() -> int:
    base = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get("SUPABASE_URL", "")).rstrip("/")
    if not base:
        print(__doc__)
        return 2
    url = f"{base}/auth/v1/.well-known/jwks.json"
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            body = json.load(resp)
    except urllib.error.HTTPError as exc:
        print(f"{url} -> HTTP {exc.code}")
        return 1
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        print(f"{url} -> could not fetch JWKS ({type(exc).__name__})")
        return 1

    keys = body.get("keys", [])
    asymmetric = [k for k in keys if k.get("kty") in ("EC", "RSA", "OKP")]
    if asymmetric:
        for k in asymmetric:
            print(f"  kid={k.get('kid')} alg={k.get('alg')} kty={k.get('kty')}")
        print("Mode: ASYMMETRIC signing keys -> verify via JWKS; leave SUPABASE_JWT_SECRET unset.")
    else:
        print("Mode: LEGACY HS256 shared secret -> set SUPABASE_JWT_SECRET, or rotate to signing keys.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
