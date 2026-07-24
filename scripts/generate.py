"""
Generates schema.sql and data.sql for both expert systems (distillation
pairing, tank control) from the rule tables derived from the course report.
Run once to (re)produce the .sql files checked into the repo.
"""
import itertools
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OUT_DIST_SCHEMA = os.path.join(BASE, "distillation_pairing", "schema.sql")
OUT_DIST_DATA = os.path.join(BASE, "distillation_pairing", "data.sql")
OUT_TANK_SCHEMA = os.path.join(BASE, "tank_control", "schema.sql")
OUT_TANK_DATA = os.path.join(BASE, "tank_control", "data.sql")

# ---------------------------------------------------------------------------
# Distillation pairing
# ---------------------------------------------------------------------------

DIST_VARS = [
    (1, "V in Top Product", "Vapour in Top Product"),
    (2, "P range of column", "Pressure range of column"),
    (3, "NC in VF", "Non-Condensable Components in Venting Flow"),
    (4, "PC Str Sch Sug", "Pressure Control structure scheme suggestion"),
    (5, "RR", "Reflux Ratio"),
    (6, "BR", "Boilup Ratio"),
    (7, "BR/2 in Comp RR", "BR/2 in Comparison with RR"),
    (8, "Des Pro for C", "Desirable Product for Controlling"),
    (9, "CC Str Sch Sug F One", "Composition Control Structure Scheme Suggestion For One Point Controlling"),
    (10, "CC Str Sch Sug F Two", "Composition Control Structure Scheme Suggestion For Two Point Controlling"),
]

DIST_LABELS = [
    (1, 1, "Neglect", "There is Neglectable Vapour in Top Product", None),
    (1, 2, "Consider", "There is Considerable Vapour in Top Product", None),
    (2, 1, "Sub-atm", "Sub-atmospheric pressure range of column operation", None),
    (2, 2, "Above-atm or Atm", "Above-atmospheric or atmospheric pressure range of column operation", None),
    (3, 1, "Neglect", "There is Neglectable Non-Condensable Component in Venting Flow", None),
    (3, 2, "Consider", "There is Considerable Non-Condensable Component in Venting Flow", None),
]
for i in range(1, 9):
    DIST_LABELS.append((4, i, None, f"Pressure Control structure scheme suggestion is number {i}",
                         f"images/PressureScheme/{i}.jpg"))
DIST_LABELS += [
    (5, 1, "Small", "Reflux Ratio value is Small", None),
    (5, 2, "Med", "Reflux Ratio value is Medium", None),
    (5, 3, "Large", "Reflux Ratio value is Large", None),
    (6, 1, "Small", "Boilup Ratio value is Small", None),
    (6, 2, "Medium", "Boilup Ratio value is Medium", None),
    (6, 3, "Large", "Boilup Ratio value is Large", None),
    (7, 1, "Bigger", "BR/2 is Bigger than RR", None),
    (7, 2, "Smaller", "BR/2 is Smaller than RR", None),
    (8, 1, "Top", "Top Product is More Desirable", None),
    (8, 2, "Bot", "Bottom Product is More Desirable", None),
]
for i in range(1, 7):
    DIST_LABELS.append((9, i, None,
                         f"Composition Control Structure Scheme Suggestion For One Point Controlling is number {i}",
                         f"images/OnePoint/{i}.jpg"))
for i in range(1, 4):
    DIST_LABELS.append((10, i, None,
                         f"Composition Control Structure Scheme Suggestion For Two Point Controlling is number {i}",
                         f"images/TwoPoint/{i}.jpg"))

# Pressure rules: (VapTop, Prange, NonCond) -> pressure structure LID (1-8)
# Derived from the report's discussion of figures 2-9 (see README).
PRESSURE_RULES = {
    (1, 1, 1): 1,  # sub-atm, negligible vapour, negligible NC   -> fig 2
    (1, 1, 2): 6,  # sub-atm, negligible vapour, considerable NC -> fig 7 (dry system)
    (2, 1, 1): 5,  # sub-atm, considerable vapour, negligible NC -> fig 6 (dry system)
    (2, 1, 2): 4,  # sub-atm, considerable vapour, considerable NC -> fig 5
    (1, 2, 1): 3,  # atm, negligible vapour, negligible NC       -> fig 4
    (1, 2, 2): 2,  # atm, negligible vapour, considerable NC     -> fig 3
    (2, 2, 1): 8,  # atm, considerable vapour, negligible NC     -> fig 9
    (2, 2, 2): 7,  # atm, considerable vapour, considerable NC   -> fig 8
}


def material_balance(rr_lid, br_lid, comp_lid):
    """RR/BR/comp -> 'DB' | 'LB' | 'DV' per Table 1 of the report."""
    if rr_lid == 1 and br_lid == 1:
        return "DB"
    if br_lid == 1:  # rr Med/Large
        return "LB"
    if rr_lid == 1:  # br Medium/Large
        return "DV"
    if rr_lid == 2 and br_lid == 2:
        return "DV" if comp_lid == 1 else "LB"
    if rr_lid == 3 and br_lid == 2:
        return "LB"
    if rr_lid in (1, 2) and br_lid == 3:
        return "DV"
    if rr_lid == 3 and br_lid == 3:
        return "DV" if comp_lid == 1 else "LB"
    raise ValueError((rr_lid, br_lid, comp_lid))


TWO_POINT_NAME_TO_LID = {"DV": 1, "LB": 2, "LV": 3}
MB_TO_TWO_POINT = {"LB": "DV", "DV": "LB", "DB": "LV"}
MB_TO_ONE_POINT = {  # (material balance, desired product) -> one-point structure LID
    ("DB", 1): 1, ("DB", 2): 2,
    ("LB", 1): 3, ("LB", 2): 4,
    ("DV", 1): 5, ("DV", 2): 6,
}

rules_two_point = []  # (rid, evid, lid, is_premise)
rules_one_point = []
rid = 1

# Pressure rules, shared by both modes.
for (vap, prange, nc), pc_lid in PRESSURE_RULES.items():
    for table in (rules_two_point, rules_one_point):
        table.append((rid, 1, vap, 1))
        table.append((rid, 2, prange, 1))
        table.append((rid, 3, nc, 1))
        table.append((rid, 4, pc_lid, 0))
    rid += 1

pressure_rule_count = rid - 1

# Two-point composition rules: RR x BR x comp -> two-point structure (EVID 10)
for rr, br, comp in itertools.product((1, 2, 3), (1, 2, 3), (1, 2)):
    mb = material_balance(rr, br, comp)
    lid = TWO_POINT_NAME_TO_LID[MB_TO_TWO_POINT[mb]]
    rules_two_point.append((rid, 5, rr, 1))
    rules_two_point.append((rid, 6, br, 1))
    rules_two_point.append((rid, 7, comp, 1))
    rules_two_point.append((rid, 10, lid, 0))
    rid += 1

# One-point composition rules: RR x BR x comp x DesPro -> one-point structure (EVID 9)
rid_op = pressure_rule_count + 1
for rr, br, comp, despro in itertools.product((1, 2, 3), (1, 2, 3), (1, 2), (1, 2)):
    mb = material_balance(rr, br, comp)
    lid = MB_TO_ONE_POINT[(mb, despro)]
    rules_one_point.append((rid_op, 5, rr, 1))
    rules_one_point.append((rid_op, 6, br, 1))
    rules_one_point.append((rid_op, 7, comp, 1))
    rules_one_point.append((rid_op, 8, despro, 1))
    rules_one_point.append((rid_op, 9, lid, 0))
    rid_op += 1

# ---------------------------------------------------------------------------
# Tank control
# ---------------------------------------------------------------------------

TANK_VARS = [
    (1, "Level", "Level Of liquid in Tank"),
    (2, "Temperature", "Temperature Of liquid in Tank"),
    (3, "L Err", "Level Error"),
    (4, "T Err", "Temperature Error"),
    (5, "Inlet Valve Pos Ch", "Inlet Valve position Changing"),
    (6, "Heat Change", "Heat Change"),
    (7, "Rate of L Err", "Rate Of Level Error"),
    (8, "Rate of T Err", "Rate Of Temperature Error"),
    (9, "Volatility", "Volatility"),
]

TANK_LABELS = [
    (1, 1, "Small", "Level Value is Small"),
    (1, 2, "Med", "Level Value is Medium"),
    (1, 3, "Large", "Level Value is Large"),
    (2, 1, "Small", "Temperature Value is Small"),
    (2, 2, "Med", "Temperature Value is Medium"),
    (2, 3, "Large", "Temperature Value is Large"),
    (3, 1, "Neg", "Level Error is Negative"),
    (3, 2, "Zero", "Level Error is Zero"),
    (3, 3, "Pos", "Level Error is Positive"),
    (4, 1, "Neg", "Temperature Error is Negative"),
    (4, 2, "Zero", "Temperature Error is Zero"),
    (4, 3, "Pos", "Temperature Error is Positive"),
    (5, 1, "Neg Large", "Decrease Valve Opening as Negative Large"),
    (5, 2, "Neg Med", "Decrease Valve Opening as Negative Medium"),
    (5, 3, "Neg Small", "Decrease Valve Opening as Negative Small"),
    (5, 4, "Zero", "Do Not Change Valve Opening"),
    (5, 5, "Pos Small", "Increase Valve Opening as Positive Small"),
    (5, 6, "Pos Med", "Increase Valve Opening as Positive Medium"),
    (5, 7, "Pos Large", "Increase Valve Opening as Positive Large"),
    (6, 1, "Neg Large", "Decrease Heat Change as Negative Large"),
    (6, 2, "Neg Med", "Decrease Heat Change as Negative Medium"),
    (6, 3, "Neg Small", "Decrease Heat Change as Negative Small"),
    (6, 4, "Zero", "Do Not Change Heat Change"),
    (6, 5, "Pos Small", "Increase Heat Change as Positive Small"),
    (6, 6, "Pos Med", "Increase Heat Change as Positive Medium"),
    (6, 7, "Pos Large", "Increase Heat Change as Positive Large"),
    (7, 1, "Neg", "Rate Of Level Error is Negative"),
    (7, 2, "Zero", "Rate Of Level Error is Zero"),
    (7, 3, "Pos", "Rate Of Level Error is Positive"),
    (8, 1, "Neg", "Rate Of Temperature Error is Negative"),
    (8, 2, "Zero", "Rate Of Temperature Error is Zero"),
    (8, 3, "Pos", "Rate Of Temperature Error is Positive"),
    (9, 1, "Small", "Volatility Value is Small"),
    (9, 2, "Large", "Volatility Value is Large"),
]

OUTPUT_LEVELS = {-3: 1, -2: 2, -1: 3, 0: 4, 1: 5, 2: 6, 3: 7}  # index -> output LID


def base_output(e_lid, de_lid):
    """error(1..3=Neg/Zero/Pos), rate(1..3) -> 7-level output index, PD-style diagonal table."""
    e_idx = e_lid - 2   # -1, 0, 1
    de_idx = de_lid - 2
    idx = max(-3, min(3, 2 * e_idx + de_idx))
    return OUTPUT_LEVELS[idx]


def shrink_toward_zero(lid):
    """One-step reduction in output magnitude (used when volatility is Large)."""
    return lid - 1 if lid > 4 else (lid + 1 if lid < 4 else lid)


tank_rules = []  # (rid, evid, lid, is_premise)
rid = 1
for l_err, t_err, rate_l, rate_t, vol in itertools.product(
        (1, 2, 3), (1, 2, 3), (1, 2, 3), (1, 2, 3), (1, 2)):
    valve_lid = base_output(l_err, rate_l)
    heat_lid = base_output(t_err, rate_t)
    if vol == 2:  # Large volatility -> dampen the heat response
        heat_lid = shrink_toward_zero(heat_lid)
    tank_rules.append((rid, 3, l_err, 1))
    tank_rules.append((rid, 4, t_err, 1))
    tank_rules.append((rid, 7, rate_l, 1))
    tank_rules.append((rid, 8, rate_t, 1))
    tank_rules.append((rid, 9, vol, 1))
    tank_rules.append((rid, 5, valve_lid, 0))
    tank_rules.append((rid, 6, heat_lid, 0))
    rid += 1

assert rid - 1 == 162, rid - 1

# ---------------------------------------------------------------------------
# Emit SQL
# ---------------------------------------------------------------------------


def sql_str(s):
    if s is None:
        return "NULL"
    return "'" + s.replace("'", "''") + "'"


DIST_SCHEMA = """-- Distillation column control-structure pairing expert system.
-- See ../README.md for the design and how the rule tables were derived.

CREATE TABLE vars (
    evid INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL
);

CREATE TABLE var_labels (
    evid INTEGER NOT NULL REFERENCES vars(evid),
    lid INTEGER NOT NULL,
    name TEXT,
    description TEXT NOT NULL,
    address TEXT,
    PRIMARY KEY (evid, lid)
);

CREATE TABLE available_facts (
    evid INTEGER NOT NULL,
    lid INTEGER NOT NULL,
    PRIMARY KEY (evid, lid)
);

-- One row per (rule, variable) the rule references: is_premise=1 rows are
-- the conditions that must all be present in available_facts for the rule
-- to fire; the single is_premise=0 row per rule is its conclusion.

CREATE TABLE rules_two_point (
    rid INTEGER NOT NULL,
    evid INTEGER NOT NULL,
    lid INTEGER NOT NULL,
    is_premise INTEGER NOT NULL,
    PRIMARY KEY (rid, evid)
);

CREATE TABLE rules_one_point (
    rid INTEGER NOT NULL,
    evid INTEGER NOT NULL,
    lid INTEGER NOT NULL,
    is_premise INTEGER NOT NULL,
    PRIMARY KEY (rid, evid)
);
"""

TANK_SCHEMA = """-- Tank level/temperature control-action expert system.
-- See ../README.md for the design and how the rule table was derived.

CREATE TABLE vars (
    evid INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL
);

CREATE TABLE var_labels (
    evid INTEGER NOT NULL REFERENCES vars(evid),
    lid INTEGER NOT NULL,
    name TEXT,
    description TEXT NOT NULL,
    PRIMARY KEY (evid, lid)
);

CREATE TABLE available_facts (
    evid INTEGER NOT NULL,
    lid INTEGER NOT NULL,
    PRIMARY KEY (evid, lid)
);

CREATE TABLE rules (
    rid INTEGER NOT NULL,
    evid INTEGER NOT NULL,
    lid INTEGER NOT NULL,
    is_premise INTEGER NOT NULL,
    PRIMARY KEY (rid, evid)
);
"""

with open(OUT_DIST_SCHEMA, "w", newline="\n") as f:
    f.write(DIST_SCHEMA)

with open(OUT_TANK_SCHEMA, "w", newline="\n") as f:
    f.write(TANK_SCHEMA)

with open(OUT_DIST_DATA, "w", newline="\n") as f:
    f.write("-- Generated by scripts/generate.py. Do not edit by hand.\n\n")
    f.write("INSERT INTO vars (evid, name, description) VALUES\n")
    f.write(",\n".join(f"({e}, {sql_str(n)}, {sql_str(d)})" for e, n, d in DIST_VARS))
    f.write(";\n\n")
    f.write("INSERT INTO var_labels (evid, lid, name, description, address) VALUES\n")
    f.write(",\n".join(f"({e}, {l}, {sql_str(n)}, {sql_str(d)}, {sql_str(a)})"
                        for e, l, n, d, a in DIST_LABELS))
    f.write(";\n\n")
    f.write("INSERT INTO rules_two_point (rid, evid, lid, is_premise) VALUES\n")
    f.write(",\n".join(f"({r}, {e}, {l}, {p})" for r, e, l, p in rules_two_point))
    f.write(";\n\n")
    f.write("INSERT INTO rules_one_point (rid, evid, lid, is_premise) VALUES\n")
    f.write(",\n".join(f"({r}, {e}, {l}, {p})" for r, e, l, p in rules_one_point))
    f.write(";\n")

with open(OUT_TANK_DATA, "w", newline="\n") as f:
    f.write("-- Generated by scripts/generate.py. Do not edit by hand.\n\n")
    f.write("INSERT INTO vars (evid, name, description) VALUES\n")
    f.write(",\n".join(f"({e}, {sql_str(n)}, {sql_str(d)})" for e, n, d in TANK_VARS))
    f.write(";\n\n")
    f.write("INSERT INTO var_labels (evid, lid, name, description) VALUES\n")
    f.write(",\n".join(f"({e}, {l}, {sql_str(n)}, {sql_str(d)})" for e, l, n, d in TANK_LABELS))
    f.write(";\n\n")
    f.write("INSERT INTO rules (rid, evid, lid, is_premise) VALUES\n")
    f.write(",\n".join(f"({r}, {e}, {l}, {p})" for r, e, l, p in tank_rules))
    f.write(";\n")

print("pressure rules:", pressure_rule_count)
print("two-point rows:", len(rules_two_point))
print("one-point rows:", len(rules_one_point))
print("tank rule count:", rid - 1, "tank rows:", len(tank_rules))
