"""MCP server nad PostgreSQL e-shopu. Připojení je v ESHOP_DATABASE_URL."""

import os

import psycopg
from fastmcp import FastMCP
from psycopg.rows import dict_row

mcp = FastMCP("eshop")


@mcp.tool
def sql_dotaz(dotaz: str) -> str:
    """Jeden SELECT nad e-shopem. Bez středníku na konci, bez zápisu.

    Tabulka products(id, sku, name, brand, category, price, stock_quantity).
    price je částka uložená v databázi, v tomto katalogu v USD.
    """
    query = dotaz.strip().rstrip(";").strip()
    head = query.lstrip("(").lower()
    if not query or not (head.startswith("select") or head.startswith("with")):
        return "Povolen je jen jeden SELECT."
    if ";" in query:
        return "Povolen je jen jeden příkaz."
    wrapped = f"SELECT * FROM ({query}) AS vysledek LIMIT 30"
    url = os.environ.get("ESHOP_DATABASE_URL", "").strip()
    if not url:
        return "Chybí ESHOP_DATABASE_URL v konfiguraci."
    try:
        with psycopg.connect(url, connect_timeout=8, row_factory=dict_row) as connection:
            connection.execute("SET TRANSACTION READ ONLY")
            rows = connection.execute(wrapped).fetchall()
    except psycopg.Error as error:
        return f"Databáze nedostupná: {error}"
    if not rows:
        return "Dotaz nevrátil žádný řádek."
    columns = list(rows[0].keys())
    lines = [" | ".join(columns)]
    lines.extend(" | ".join(str(row[column]) for column in columns) for row in rows)
    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run(show_banner=False)
