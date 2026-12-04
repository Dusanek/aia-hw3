"""ReAct agent e-shopu. Nástroje bere z MCP serverů, ne z dekorátoru @tool.

Načte produkty z PostgreSQL, ceny najde na Heurece a shrnutí pošle Gmailem.

Spuštění:
    uv run agent.py
    uv run agent.py "U kterého produktu jsme nejdražší?"
"""

import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.mcp import MCPAdapter
from langchain_core.messages import ToolMessage
from langchain_openai import ChatOpenAI

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")


def server_path(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise SystemExit(f"Chybí {name}. Zkopíruj .env.example na .env a doplň konfiguraci.")
    path = Path(value)
    return str(path if path.is_absolute() else ROOT / path)


def server_env() -> dict[str, str]:
    env = dict(os.environ)
    env["FASTMCP_LOG_LEVEL"] = "WARNING"
    return env


MCP_CONFIG = {
    "mcpServers": {
        "eshop": {
            "command": sys.executable,
            "args": [server_path("MCP_ESHOP_PATH")],
            "env": server_env(),
        },
        "heureka": {
            "command": sys.executable,
            "args": [server_path("MCP_HEUREKA_PATH")],
            "env": server_env(),
        },
        "kalkulacka": {
            "command": sys.executable,
            "args": [server_path("MCP_KALKULACKA_PATH")],
            "env": server_env(),
        },
        "gmail": {
            "command": sys.executable,
            "args": [server_path("MCP_GMAIL_PATH")],
            "env": server_env(),
        },
    }
}

DEFAULT_QUESTION = (
    "Načti z databáze 5 nejdráží produktů, každý vyhledej na Heurece "
    "a pošli e-mailem, co Heureka k těm názvům nabízí. "
    "Naši cenu nech v USD a cenu z Heureky v Kč, nepřeváděj je."
)


def model():
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("Chybí OPENAI_API_KEY. Zkopíruj .env.example na .env a doplň klíč.")
    kwargs = {
        "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        "api_key": api_key,
    }
    base_url = os.environ.get("OPENAI_BASE_URL")
    if base_url:
        kwargs["base_url"] = base_url
    return ChatOpenAI(**kwargs)


async def main() -> None:
    question = " ".join(sys.argv[1:]).strip() or DEFAULT_QUESTION
    tools = await MCPAdapter(MCP_CONFIG).list_tools()
    print(f"{len(tools)} nástrojů: {[tool.name for tool in tools]}")

    recipient = os.environ.get("GMAIL_TO", "").strip() or "adresu z GMAIL_TO"
    agent = create_agent(
        name="cenovy_agent",
        model=model(),
        tools=tools,
        system_prompt=(
            "Jsi cenový analytik e-shopu. Odpovídáš česky a jen podle nástrojů. Ceny si nevymýšlíš.\n"
            "sql_dotaz čte PostgreSQL, tabulku products (name, brand, price, stock_quantity). "
            "price je v USD.\n"
            "heureka(dotaz) hledá na Heureka.cz a vrací ceny v Kč. "
            "Když název produktu na Heurece nesedí s naším, napiš, že v katalogu není, a cenu nepoužívej.\n"
            "USD a Kč nesčítáš a nepřevádíš. spocitej použij jen když obě čísla jsou ve stejné měně.\n"
            f"Shrnutí pošli nástrojem posli_email na {recipient}. "
            "Když odeslání selže, srovnání stejně vypiš v odpovědi."
        ),
    )

    async for step in agent.astream(
        {"messages": [{"role": "user", "content": question}]},
        stream_mode="updates",
    ):
        for node_name, node_output in step.items():
            print(f"\n{'=' * 60}\nKrok: {node_name}\n{'=' * 60}")
            for message in node_output.get("messages", []):
                if getattr(message, "tool_calls", None):
                    for call in message.tool_calls:
                        print(f"  nástroj {call['name']}({call['args']})")
                if isinstance(message, ToolMessage):
                    print(f"  výsledek: {message.text[:500]}")
                elif getattr(message, "content", None) and not getattr(message, "tool_calls", None):
                    print(f"  odpověď: {message.content}")


if __name__ == "__main__":
    asyncio.run(main())
