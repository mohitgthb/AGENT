"""Run from aura/ with a disposable local PostgreSQL database."""
import argparse
import asyncio
import os
from pathlib import Path

from backend.app.agent.memory import Journal
from backend.app.agent.runtime import AgentRuntime
from backend.app.agent.hybrid_planner import HybridPlanner
from backend.app.agent.schemas import TaskRequest


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["migrate", "run", "inspect"])
    parser.add_argument("task_id", nargs="?")
    args = parser.parse_args()
    dsn = os.getenv("AURA_DATABASE_URL")
    if not dsn:
        parser.error("Set AURA_DATABASE_URL first")
    if args.command == "migrate":
        import psycopg
        with psycopg.connect(dsn, autocommit=True) as conn:
            conn.execute(Path("migrations/001_memory.sql").read_text())
        print("Memory table ready")
        return
    if not args.task_id:
        parser.error("Provide a stable task ID")
    if args.command == "run":
        result = await AgentRuntime(planner=HybridPlanner(llm_planner=None)).run(TaskRequest(
            task_id=args.task_id, goal="Search for Laptop Beta and compare it."))
        print(result.status, result.summary, result.action_count)
    journal = Journal(dsn, args.task_id)
    for name, row in [("Latest", await journal.latest()),
                      ("Checkpoint", await journal.latest(True))]:
        print(name, row[:2] if row else "none")


if __name__ == "__main__":
    asyncio.run(main())
