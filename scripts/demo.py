"""Loads both expert systems into in-memory SQLite databases and runs a few
example fact sets through them, printing the fired rules' conclusions.
"""
import sqlite3
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_db(schema_path, data_path):
    conn = sqlite3.connect(":memory:")
    with open(schema_path) as f:
        conn.executescript(f.read())
    with open(data_path) as f:
        conn.executescript(f.read())
    return conn


def set_facts(conn, facts):
    conn.execute("DELETE FROM available_facts")
    conn.executemany("INSERT INTO available_facts (evid, lid) VALUES (?, ?)", facts)
    conn.commit()


def run_query(conn, query_path, query_index=0):
    with open(query_path) as f:
        queries = [q.strip() for q in f.read().split(";") if q.strip() and not q.strip().startswith("--")]
    # queries.sql has comment lines mixed in; split on blank-separated statements properly instead
    return conn.execute(_extract_statement(query_path, query_index)).fetchall()


def _extract_statement(query_path, index):
    with open(query_path) as f:
        text = f.read()
    statements = [s.strip() for s in text.split(";\n") if s.strip()]
    # drop pure-comment chunks
    statements = [s for s in statements if any(
        line.strip() and not line.strip().startswith("--") for line in s.splitlines())]
    return statements[index]


def main():
    dist_conn = load_db(
        os.path.join(BASE, "distillation_pairing", "schema.sql"),
        os.path.join(BASE, "distillation_pairing", "data.sql"),
    )
    dist_queries = os.path.join(BASE, "distillation_pairing", "queries.sql")

    tank_conn = load_db(
        os.path.join(BASE, "tank_control", "schema.sql"),
        os.path.join(BASE, "tank_control", "data.sql"),
    )
    tank_query = os.path.join(BASE, "tank_control", "queries.sql")

    print("=== Distillation pairing: two-point control ===")
    print("Facts: negligible vapour(1,1), sub-atm(2,1), negligible NC(3,1), "
          "RR=Large(5,3), BR=Small(6,1), BR/2 smaller than RR(7,2)")
    set_facts(dist_conn, [(1, 1), (2, 1), (3, 1), (5, 3), (6, 1), (7, 2)])
    for row in run_query(dist_conn, dist_queries, 0):
        print(" ", row)

    print("\n=== Distillation pairing: one-point control ===")
    print("Facts: considerable vapour(1,2), atm(2,2), considerable NC(3,2), "
          "RR=Med(5,2), BR=Medium(6,2), BR/2 bigger than RR(7,1), Top desired(8,1)")
    set_facts(dist_conn, [(1, 2), (2, 2), (3, 2), (5, 2), (6, 2), (7, 1), (8, 1)])
    for row in run_query(dist_conn, dist_queries, 1):
        print(" ", row)

    print("\n=== Tank control ===")
    print("Facts: level error Neg(3,1), temp error Pos(4,3), rate of level err "
          "Zero(7,2), rate of temp err Pos(8,3), volatility Large(9,2)")
    set_facts(tank_conn, [(3, 1), (4, 3), (7, 2), (8, 3), (9, 2)])
    for row in run_query(tank_conn, tank_query, 0):
        print(" ", row)


if __name__ == "__main__":
    main()
