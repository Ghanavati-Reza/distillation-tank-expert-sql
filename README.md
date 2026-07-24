# Rule-Based Expert Systems in SQL

A project for a graduate Expert Systems course: two knowledge-based advisory
systems, encoded entirely as relational rule tables and queried with plain
SQL. No application code runs the inference — a rule "fires" when a single
query finds every one of its premises present among the supplied facts.

1. **Distillation column control-structure pairing** — given properties of
   a column (pressure range, vapor/non-condensables at the top, reflux and
   boilup ratios, desired product), suggests which physical variables should
   control column pressure and product composition.
2. **Tank level/temperature control action** — given level and temperature
   error (and their rates of change) plus liquid volatility, suggests how
   much to change the inlet valve position and the heat input.

## Design: rules as data, not code

Each system has one `available_facts` table holding the (variable, label)
pairs currently known — e.g. `(evid=2, lid=1)` for "pressure range is
sub-atmospheric." Every rule is a set of rows in a `rules` table: some rows
are its premises (`is_premise = 1`), and exactly one is its conclusion
(`is_premise = 0`). A rule fires when *all* of its premise rows have a
matching row in `available_facts`:

```sql
SELECT vl.evid, vl.lid, vl.description
FROM rules r
JOIN var_labels vl ON vl.evid = r.evid AND vl.lid = r.lid
WHERE r.is_premise = 0
  AND r.rid IN (
      SELECT r2.rid
      FROM rules r2
      JOIN available_facts f ON f.evid = r2.evid AND f.lid = r2.lid
      WHERE r2.is_premise = 1
      GROUP BY r2.rid
      HAVING COUNT(*) = (
          SELECT COUNT(*) FROM rules r3
          WHERE r3.rid = r2.rid AND r3.is_premise = 1
      )
  );
```

The `HAVING COUNT(*) = (...)` compares how many of a rule's premises are
satisfied against how many premises that rule actually has, so the same
query matches rules with any number of premises — nothing about the fact
count is hard-coded per rule type.

Both systems are plain SQLite; `schema.sql` creates the tables, `data.sql`
populates them, `queries.sql` holds the rule-matching query for that system.

## Distillation pairing: rule content

Two independent rule groups share the same query, distinguished by the
premises they declare:

- **Pressure control** (8 rules, `EVID 1,2,3` premises: vapor in top
  product, pressure range, non-condensables in venting → `EVID 4`
  conclusion, one of 8 named structures). The 8 combinations of the three
  binary facts are matched to the 8 pressure-control structures described
  in the report, each backed by a specific passage (e.g. vacuum with a
  negligible vent works regardless of non-condensables → structure 1;
  atmospheric with a vent present and heavy non-condensables → structure 7).
- **Composition control**, in two variants matching the report's one-point
  vs. two-point control:
  - *Two-point* (`rules_two_point`, `EVID 5,6,7` premises: reflux ratio,
    boilup ratio, and their comparison → `EVID 10` conclusion: DV/LB/LV) —
    18 rules derived from the report's material-balance pairing table
    (Reflux Ratio × Boilup Ratio buckets, with the comparison fact
    resolving the two ambiguous diagonal cells).
  - *One-point* (`rules_one_point`, adds `EVID 8`: desired product →
    `EVID 9` conclusion, one of 6 structures) — 36 rules: the same
    material-balance logic, further split by which product (top/bottom)
    is the one being controlled.

The images referenced by `var_labels.address` (`images/PressureScheme/*`,
`images/OnePoint/*`, `images/TwoPoint/*`) are the structure diagrams from
the original report.

## Tank control: rule content

162 rules (`3×3×3×3×2`, one per combination of level error, temperature
error, rate of level error, rate of temperature error, and volatility —
matching the report's own count), each concluding both an inlet-valve
change and a heat change. The two outputs are computed independently:

- **Valve change** depends only on level error and its rate, via a
  standard symmetric error/rate-of-error rule table (7 output levels from
  strongly-decrease to strongly-increase).
- **Heat change** uses the same table on temperature error and its rate,
  then is damped one step toward zero when volatility is "Large" (a
  volatile liquid overshoots more per unit of heat added, so smaller
  corrections avoid overcorrecting).

## Repository layout

```
distillation_pairing/
  schema.sql      table definitions
  data.sql        existing vars, labels, and all rules (generated)
  queries.sql     the two-point and one-point matching queries
  images/         structure diagrams referenced by var_labels.address
tank_control/
  schema.sql
  data.sql        (generated)
  queries.sql
scripts/
  generate.py               rebuilds both data.sql files from the rule logic above
  demo.py                   loads both systems into SQLite and runs example fact sets
  build_databases.m         builds distillation_pairing.db / tank_control.db from the .sql files
  split_sql_statements.m    shared helper: splits a .sql file into individual statements
gui/
  DistillationPairingApp.m  MATLAB App for the distillation pairing advisor
  TankControlApp.m          MATLAB App for the tank control-action advisor
```

## Usage

### Python (no dependencies beyond the standard library)

```
python scripts/demo.py
```

Or load a system directly with the `sqlite3` CLI:

```
sqlite3 dist.db < distillation_pairing/schema.sql
sqlite3 dist.db < distillation_pairing/data.sql
sqlite3 dist.db "INSERT INTO available_facts VALUES (1,1),(2,1),(3,1),(5,3),(6,1),(7,2);"
sqlite3 dist.db < distillation_pairing/queries.sql
```

### MATLAB GUI

Requires MATLAB with Database Toolbox (for the built-in `sqlite()` connection).

```matlab
addpath('gui'); addpath('scripts');
DistillationPairingApp;   % or: TankControlApp;
```

Each app builds its `.db` file on first run (via `build_databases.m`) if it
doesn't already exist, then lets you pick fact values from dropdowns and
press Evaluate. The distillation app additionally shows the resulting
structure diagram(s) inline.

![Distillation pairing advisor](gui/screenshots/distillation_pairing_app.png)
![Tank control-action advisor](gui/screenshots/tank_control_app.png)

## Example output

```
=== Distillation pairing: two-point control ===
Facts: negligible vapour, sub-atm, negligible NC, RR=Large, BR=Small, BR/2 smaller than RR
  Pressure Control structure scheme suggestion is number 1   (images/PressureScheme/1.jpg)
  Composition Control Structure Scheme Suggestion For Two Point Controlling is number 1  (images/TwoPoint/1.jpg)

=== Distillation pairing: one-point control ===
Facts: considerable vapour, atm, considerable NC, RR=Med, BR=Medium, BR/2 bigger than RR, Top desired
  Pressure Control structure scheme suggestion is number 7   (images/PressureScheme/7.jpg)
  Composition Control Structure Scheme Suggestion For One Point Controlling is number 5  (images/OnePoint/5.jpg)

=== Tank control ===
Facts: level error Neg, temp error Pos, rate of level err Zero, rate of temp err Pos, volatility Large
  Decrease Valve Opening as Negative Medium
  Increase Heat Change as Positive Medium
```

## License

MIT — see [LICENSE](LICENSE).
