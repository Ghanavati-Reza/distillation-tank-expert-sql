-- Distillation column control-structure pairing expert system.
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
