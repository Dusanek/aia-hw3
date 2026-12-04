"""MCP server, který hledá zboží na veřejném vyhledávání Heureka.cz.

Bidding API Heureky chce placený klíč, proto se bere stránka vyhledávání.
V HTML je JSON s name, minPrice a maxPrice. Ceny jsou v Kč.
"""

import json
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request

from fastmcp import FastMCP

mcp = FastMCP("heureka")
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
MARKER = '{"status":"ok","items":'


def fetch_html(url: str) -> str:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept-Language": "cs-CZ,cs;q=0.9", "Accept": "text/html"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        if error.code != 403:
            raise
    curl = shutil.which("curl") or shutil.which("curl.exe")
    if not curl:
        raise RuntimeError("Heureka vrátila 403 a curl není k dispozici.")
    completed = subprocess.run(
        [curl, "-sL", "-A", USER_AGENT, "-H", "Accept-Language: cs-CZ,cs;q=0.9", "--url", url],
        capture_output=True,
        timeout=40,
        check=False,
    )
    if completed.returncode != 0 or not completed.stdout:
        detail = completed.stderr.decode("utf-8", "replace")[:200]
        raise RuntimeError(detail or f"curl skončil kódem {completed.returncode}")
    return completed.stdout.decode("utf-8", "replace")


def offers(html: str) -> list[dict]:
    start = html.find(MARKER)
    if start < 0:
        return []
    payload, _ = json.JSONDecoder().raw_decode(html, start)
    found = []
    for item in payload.get("items", {}).get("result", []):
        if item.get("type") != "product" or item.get("minPrice") is None:
            continue
        slug = item.get("slug") or ""
        category = item.get("categorySlug") or ""
        url = f"https://{category}.heureka.cz/{slug}/" if category and slug else "https://www.heureka.cz/"
        found.append(
            {
                "nazev": item.get("name"),
                "min_kc": item.get("minPrice"),
                "max_kc": item.get("maxPrice"),
                "obchody": item.get("shopCount"),
                "url": url,
            }
        )
        if len(found) == 5:
            break
    return found


@mcp.tool
def heureka(dotaz: str) -> str:
    """Vyhledá zboží na Heureka.cz a vrátí až 5 produktů s rozsahem cen v Kč."""
    query = dotaz.strip()
    if not query:
        return "Chybí dotaz."
    url = "https://www.heureka.cz/?h%5Bfraze%5D=" + urllib.parse.quote_plus(query)
    try:
        html = fetch_html(url)
        rows = offers(html)
    except (OSError, urllib.error.URLError, json.JSONDecodeError, RuntimeError, TimeoutError) as error:
        return f"Heureka nedostupná: {error}"
    if not rows:
        return f"Na Heurece není nic k dotazu '{query}'."
    token = max(query.casefold().split(), key=len)
    exact = any(token in (row["nazev"] or "").casefold() for row in rows)
    lines = [f"Heureka.cz pro '{query}' (ceny v Kč):"]
    if not exact:
        lines.append("Žádný výsledek nemá v názvu hledaný produkt. Níže jsou jen podobné nabídky, ne naše zboží.")
    for row in rows:
        lines.append(
            f"{row['nazev']}: {row['min_kc']}–{row['max_kc']} Kč, obchodů {row['obchody']}, {row['url']}"
        )
    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run(show_banner=False)
