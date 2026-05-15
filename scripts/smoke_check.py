"""Production smoke checks for PostgreSQL, Neo4j sync, and API health.

Run after `docker compose up --build`:
  python scripts/smoke_check.py
"""

import argparse
import requests


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", default="http://127.0.0.1:5000")
    parser.add_argument("--email", default="admin@satyanetra.local")
    parser.add_argument("--password", default="password123")
    args = parser.parse_args()

    health = requests.get(f"{args.api}/health", timeout=10)
    health.raise_for_status()

    requests.post(
        f"{args.api}/register",
        json={"email": args.email, "password": args.password, "name": "Smoke Admin", "role": "admin"},
        timeout=10,
    )
    login = requests.post(f"{args.api}/login", json={"email": args.email, "password": args.password}, timeout=10)
    login.raise_for_status()
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    fetched = requests.post(f"{args.api}/fetch/twitter", json={"limit": 5}, headers=headers, timeout=20)
    fetched.raise_for_status()
    graph = requests.post(f"{args.api}/graph/build", headers=headers, timeout=30)
    graph.raise_for_status()
    overview = requests.get(f"{args.api}/dashboard/overview", headers=headers, timeout=10)
    overview.raise_for_status()

    print(
        {
            "health": health.json(),
            "postgresWriteStored": fetched.json()["stored"],
            "graph": graph.json(),
            "overviewPosts": overview.json()["totalPosts"],
        }
    )


if __name__ == "__main__":
    main()
