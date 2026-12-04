# 3. domácí úkol — agent s nástroji

ReAct agent v LangChain (`create_agent`). Nástroje běží jako MCP servery.

Načte produkty z PostgreSQL e-shopu, každý název vyhledá na Heureka.cz a shrnutí pošle přes Gmail.

| Server | Nástroj | K čemu |
| --- | --- | --- |
| `mcp/eshop_server.py` | `sql_dotaz` | PostgreSQL `ecommerce`, tabulka `products`, jen `SELECT` |
| `mcp/heureka_server.py` | `heureka` | veřejné vyhledávání Heureka.cz, ceny v Kč |
| `mcp/kalkulacka_server.py` | `spocitej` | aritmetika, když jsou obě čísla ve stejné měně |
| `mcp/gmail_server.py` | `posli_email` | odeslání shrnutí přes Gmail |

Cena v databázi školení je v USD. Heureka vrací Kč. Agent je nesčítá.

## Konfigurace a spuštění

Veškeré přístupové údaje a konfigurovatelné cesty jsou v `.env.example`, který obsahuje pouze prázdné údaje a relativní cesty k souborům projektu. Pro případné spuštění jej zkopíruj na `.env` a doplň údaje; skutečný `.env` nepatří do repozitáře. Agent jej načítá ze své složky a předává proměnné MCP serverům. Existující proměnné prostředí mají přednost.

`OPENAI_API_KEY` je klíč k modelu, `ESHOP_DATABASE_URL` připojení k PostgreSQL s tabulkou `products` (databáze ani její schéma nejsou součástí projektu). Použij databázový účet pouze pro čtení. Mail potřebuje `GMAIL_USER`, `GMAIL_APP_PASSWORD` a `GMAIL_TO`; bez nich se neodešle. Cesty `MCP_*_PATH` jsou relativní ke složce agenta nebo absolutní. `OPENAI_BASE_URL` je volitelná adresa alternativního API.

Ze složky `3-domaci-ukol` lze po doplnění konfigurace agenta spustit příkazem `uv run agent.py`.

Názvy v katalogu školení (SmartLine Tablet a podobně) na Heurece nejsou. Nástroj hledá doopravdy a napíše, že přesná shoda chybí.
