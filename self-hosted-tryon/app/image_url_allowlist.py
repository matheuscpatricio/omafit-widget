from urllib.parse import urlparse

ALLOWED_HOST_SUFFIXES = (
    ".supabase.co",
    ".supabase.in",
    ".shopify.com",
    ".shopifycdn.com",
    ".myshopify.com",
    ".myvtex.com",
    ".vtexassets.com",
    ".vteximg.com.br",
    ".mitiendanube.com",
    ".tiendanube.com",
    ".lojavirtualnuvem.com.br",
    ".nuvemshop.com.br",
)


def is_allowed_tryon_image_url(raw_url: str) -> bool:
    try:
        parsed = urlparse(str(raw_url or "").strip())
    except Exception:
        return False

    if parsed.scheme != "https":
        return False
    if parsed.username or parsed.password:
        return False

    host = (parsed.hostname or "").lower()
    if not host or host == "localhost" or host.endswith(".localhost"):
        return False
    if host in {"omafit.co", "www.omafit.co"}:
        return True
    return any(host.endswith(suffix) for suffix in ALLOWED_HOST_SUFFIXES)
