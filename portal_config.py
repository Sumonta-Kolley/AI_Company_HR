"""Local defaults and explicit HTTPS configuration for a hosted portal."""
import os
from urllib.parse import urlsplit


def browser_settings():
    origin = os.getenv("PORTAL_PUBLIC_ORIGIN", "").strip().rstrip("/")
    vercel = bool(os.getenv("VERCEL"))
    hosted = bool(origin or vercel)
    hosts = ["localhost", "127.0.0.1"]
    if hosted:
        origins = set()
    else:
        hosts.append("testserver")
        origins = {f"http://{host}:{port}" for host in ("localhost", "127.0.0.1")
                   for port in (8000, 5173, 8765)}
        origins.add("http://testserver")
    public_origins = [origin] if origin else []
    if vercel:
        # Only this deployment's exact generated URLs, never a *.vercel.app wildcard.
        for key in ("VERCEL_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
            domain = os.getenv(key, "").strip()
            if domain:
                public_origins.append("https://" + domain)
    for origin in public_origins:
        parsed = urlsplit(origin)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
                or parsed.path or parsed.query or parsed.fragment or "*" in parsed.netloc):
            raise ValueError("PORTAL_PUBLIC_ORIGIN must be an HTTPS origin, e.g. https://your-app.vercel.app")
        hosts.append(parsed.hostname)
        origins.add(origin)
    return {"hosts": hosts, "origins": origins, "hosted": hosted,
            "secure_cookie": hosted or os.getenv("PORTAL_COOKIE_SECURE") == "true"}
