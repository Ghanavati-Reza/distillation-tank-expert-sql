-- Tank level/temperature control-action expert system.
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
