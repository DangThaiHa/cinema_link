"""Nạp các CSV của đồ thị vào named graph trên ArangoDB local."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import quote

import requests

ROOT = Path(__file__).resolve().parents[1]
GRAPH_DIR = ROOT / "data" / "graph"
DATABASE = "film_kg"
GRAPH_NAME = "film_kg"
VERTEX_COLLECTION = "entities"
EDGE_COLLECTION = "relations"
BATCH_SIZE = 500


def stable_key(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def entity_document(row: dict[str, str]) -> dict[str, Any]:
    source_id = row["id"].strip()
    if not source_id:
        raise ValueError("Entity row has an empty id")
    return {
        "_key": stable_key(source_id),
        "source_id": source_id,
        "name": row["name"],
        "entity_type": row["type"],
        "aliases": [alias.strip() for alias in row["aliases"].split("|") if alias.strip()],
        "n_docs": int(row["n_docs"]),
        "degree": int(row["degree"]),
    }


def json_field(value: str, field_name: str) -> Any:
    try:
        return json.loads(value) if value else []
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in edge field {field_name}: {exc}") from exc


def relation_document(
    row: dict[str, str], vertex_keys: dict[str, str]
) -> dict[str, Any]:
    source_id = row["src"].strip()
    target_id = row["dst"].strip()
    if source_id not in vertex_keys or target_id not in vertex_keys:
        raise ValueError(
            f"Relation endpoint is missing from nodes.csv: {source_id!r} -> {target_id!r}"
        )
    relation_type = row["rel"].strip()
    if not relation_type:
        raise ValueError("Relation row has an empty relation type")
    key = stable_key(f"{source_id}\0{relation_type}\0{target_id}")
    return {
        "_key": key,
        "_from": f"{VERTEX_COLLECTION}/{vertex_keys[source_id]}",
        "_to": f"{VERTEX_COLLECTION}/{vertex_keys[target_id]}",
        "source_id": source_id,
        "target_id": target_id,
        "relation_type": relation_type,
        "n_docs": int(row["n_docs"]),
        "first_date": row["first_date"],
        "last_date": row["last_date"],
        "attrs": json_field(row["attrs_json"], "attrs_json"),
        "evidence": json_field(row["evidence_json"], "evidence_json"),
        "sources": json_field(row["sources_json"], "sources_json"),
    }


def chunks(rows: list[dict[str, Any]]):
    for offset in range(0, len(rows), BATCH_SIZE):
        yield rows[offset:offset + BATCH_SIZE]


class ArangoClient:
    def __init__(self, url: str, user: str, password: str, database: str):
        self.url = url.rstrip("/")
        self.database = database
        self.session = requests.Session()
        self.session.auth = (user, password)

    def request(
        self, method: str, path: str, database: str = "_system", **kwargs: Any
    ) -> Any:
        url = f"{self.url}/_db/{quote(database, safe='')}{path}"
        response = self.session.request(method, url, timeout=60, **kwargs)
        if not response.ok:
            raise RuntimeError(
                f"ArangoDB {method} {path} failed with HTTP {response.status_code}: "
                f"{response.text[:1000]}"
            )
        return response.json() if response.content else {}

    def ensure_database(self) -> None:
        databases = self.request("GET", "/_api/database")
        if self.database not in databases.get("result", []):
            self.request("POST", "/_api/database", json={"name": self.database})

    def ensure_collection(self, name: str, edge: bool = False) -> None:
        collections = self.request("GET", "/_api/collection", database=self.database)
        existing = {
            collection["name"]: collection
            for collection in collections.get("result", [])
        }
        expected_type = 3 if edge else 2
        if name in existing:
            if existing[name].get("type") != expected_type:
                raise RuntimeError(
                    f"ArangoDB collection {name!r} has the wrong type; "
                    f"expected {'edge' if edge else 'document'} collection"
                )
            return
        self.request(
            "POST",
            "/_api/collection",
            database=self.database,
            json={"name": name, "type": expected_type},
        )

    def ensure_graph(self) -> None:
        graphs = self.request("GET", "/_api/gharial", database=self.database)
        if any(graph["name"] == GRAPH_NAME for graph in graphs.get("graphs", [])):
            return
        self.request(
            "POST",
            "/_api/gharial",
            database=self.database,
            json={
                "name": GRAPH_NAME,
                "edgeDefinitions": [{
                    "collection": EDGE_COLLECTION,
                    "from": [VERTEX_COLLECTION],
                    "to": [VERTEX_COLLECTION],
                }],
                "orphanCollections": [],
            },
        )

    def clear_graph_collections(self) -> None:
        for collection in (EDGE_COLLECTION, VERTEX_COLLECTION):
            self.request(
                "PUT",
                f"/_api/collection/{quote(collection, safe='')}/truncate",
                database=self.database,
            )

    def insert_batch(self, collection: str, documents: list[dict[str, Any]]) -> None:
        result = self.request(
            "POST",
            "/_api/document",
            database=self.database,
            params={"collection": collection, "overwriteMode": "update"},
            json=documents,
        )
        if isinstance(result, list):
            errors = [item for item in result if item.get("error")]
            if errors:
                raise RuntimeError(
                    f"ArangoDB rejected {len(errors)} documents in {collection}: "
                    f"{errors[:3]}"
                )
        elif result.get("error"):
            raise RuntimeError(f"ArangoDB rejected documents in {collection}: {result}")

    def collection_count(self, collection: str) -> int:
        result = self.request(
            "GET",
            f"/_api/collection/{quote(collection, safe='')}/count",
            database=self.database,
        )
        return int(result["count"])

    def close(self) -> None:
        self.session.close()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def load_graph(client: ArangoClient, wipe: bool = False) -> tuple[int, int]:
    nodes = read_csv(GRAPH_DIR / "nodes.csv")
    edges = read_csv(GRAPH_DIR / "edges.csv")

    node_documents = [entity_document(row) for row in nodes]
    vertex_keys = {row["source_id"]: row["_key"] for row in node_documents}
    if len(vertex_keys) != len(node_documents):
        raise ValueError("nodes.csv contains duplicate entity ids")

    edge_documents = [relation_document(row, vertex_keys) for row in edges]
    edge_keys = [row["_key"] for row in edge_documents]
    if len(set(edge_keys)) != len(edge_keys):
        raise ValueError("edges.csv contains duplicate relation rows")

    client.ensure_database()
    client.ensure_collection(VERTEX_COLLECTION)
    client.ensure_collection(EDGE_COLLECTION, edge=True)
    client.ensure_graph()
    if wipe:
        client.clear_graph_collections()

    for batch in chunks(node_documents):
        client.insert_batch(VERTEX_COLLECTION, batch)
    for batch in chunks(edge_documents):
        client.insert_batch(EDGE_COLLECTION, batch)

    node_count = client.collection_count(VERTEX_COLLECTION)
    edge_count = client.collection_count(EDGE_COLLECTION)
    return node_count, edge_count


def main() -> None:
    parser = argparse.ArgumentParser(description="Nạp các tệp CSV của đồ thị vào ArangoDB local")
    parser.add_argument(
        "--wipe",
        action="store_true",
        help="xóa dữ liệu trong hai collection của đồ thị film_kg trước khi nạp",
    )
    parser.add_argument("--url", default=os.getenv("ARANGO_URL", "http://localhost:8530"))
    parser.add_argument("--user", default=os.getenv("ARANGO_USER", "root"))
    parser.add_argument("--database", default=os.getenv("ARANGO_DATABASE", DATABASE))
    args = parser.parse_args()
    password = os.getenv("ARANGO_PASSWORD") or os.getenv("ARANGO_ROOT_PASSWORD")
    if not password:
        parser.error("Cần đặt biến môi trường ARANGO_PASSWORD hoặc ARANGO_ROOT_PASSWORD")

    client = ArangoClient(args.url, args.user, password, args.database)
    try:
        node_count, edge_count = load_graph(client, wipe=args.wipe)
    finally:
        client.close()

    print(f"ArangoDB database {args.database!r}: {node_count} nodes, {edge_count} edges.")


if __name__ == "__main__":
    main()
