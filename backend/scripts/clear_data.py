#!/usr/bin/env python3
"""Clear all graph data from CognoDB."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

URI = os.getenv("COGNODB_URI", "")
USERNAME = os.getenv("COGNODB_USERNAME", "cognodb")
PASSWORD = os.getenv("COGNODB_PASSWORD", "")


def main():
    if not URI or not PASSWORD:
        print("Error: Set COGNODB_URI and COGNODB_PASSWORD in backend/.env")
        sys.exit(1)

    driver = GraphDatabase.driver(URI, auth=(USERNAME, PASSWORD))
    try:
        driver.verify_connectivity()
        with driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
        print("All graph data cleared.")
    finally:
        driver.close()


if __name__ == "__main__":
    main()
