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
premises they declare.

### Pressure control (8 rules)

Premises: vapor in the top product (neglectable/considerable), pressure
range (sub-atmospheric/atmospheric-or-above), non-condensables in the
venting flow (neglectable/considerable) — `EVID 1,2,3`. Conclusion: one of
8 named pressure-control structures — `EVID 4`. All 8 combinations of the
three binary facts are covered:

| Vapor at top | Pressure range | Non-condensables | Structure | Notes |
|---|---|---|---|---|
| Neglectable | Sub-atmospheric | Neglectable | 1 | Vacuum column, condenser-overhead pressure control |
| Neglectable | Sub-atmospheric | Considerable | 6 | Vacuum column, dry (condenser-less) ejector system |
| Considerable | Sub-atmospheric | Neglectable | 5 | Vacuum column, alternate dry ejector routing |
| Considerable | Sub-atmospheric | Considerable | 4 | Vacuum column with a real vapor product; non-condensables required in the return line |
| Neglectable | Atmospheric or above | Neglectable | 3 | Atmospheric column, direct condenser/accumulator loop |
| Neglectable | Atmospheric or above | Considerable | 2 | Same siting as structure 3, plus a purge for accumulated inerts |
| Considerable | Atmospheric or above | Neglectable | 8 | Atmospheric column, direct vent-line pressure control |
| Considerable | Atmospheric or above | Considerable | 7 | Atmospheric column, paired level/pressure controllers venting inerts once the drum fills |

### Composition control (two variants)

Both variants start from the same **material-balance pairing** — which two
of {reflux `D`, reflux-drum level `L`, boilup `V`, column-base level `B`}
control the reflux-drum and column-base levels — decided from reflux ratio
(RR) and boilup ratio (BR) buckets:

| RR \ BR | Small | Medium | Large |
|---|---|---|---|
| **Small** | DB | DV | DV |
| **Medium** | LB | DV or LB * | DV |
| **Large** | LB | LB | DV or LB * |

\* the two ambiguous diagonal cells are resolved by a fourth fact — whether
BR/2 is bigger or smaller than RR — bigger → DV, smaller → LB.

- **Two-point control** (`rules_two_point`, `EVID 5,6,7` premises: RR, BR,
  BR/2-vs-RR comparison → `EVID 10` conclusion) — 18 rules. Since both
  column-end compositions matter here, the material-balance result directly
  names the composition-control structure: `LB → DV`, `DV → LB`, `DB → LV`.
- **One-point control** (`rules_one_point`, adds `EVID 8`: desired product,
  top or bottom → `EVID 9` conclusion) — 36 rules. Only one composition is
  actively controlled, so the material-balance result is further split by
  which product is desired: `DB → structure 1 (top) / 2 (bottom)`,
  `LB → structure 3 (top) / 4 (bottom)`, `DV → structure 5 (top) / 6 (bottom)`.

The images referenced by `var_labels.address` (`images/PressureScheme/*`,
`images/OnePoint/*`, `images/TwoPoint/*`) are the corresponding structure
diagrams (P&ID sketches of each numbered scheme above).

## Tank control: rule content

162 rules — every combination of level error, temperature error, rate of
level error, rate of temperature error (each Negative/Zero/Positive), and
volatility (Small/Large): `3×3×3×3×2`. Each rule concludes both an
inlet-valve change and a heat change, computed independently from a shared
error/rate-of-error table (7 output levels, from strongly-decrease `NL` to
strongly-increase `PL`):

| error \ rate-of-error | Negative | Zero | Positive |
|---|---|---|---|
| **Negative** | NL | NM | NS |
| **Zero** | NS | Z | PS |
| **Positive** | PS | PM | PL |

- **Valve change** = this table applied to (level error, rate of level error).
- **Heat change** = this table applied to (temperature error, rate of
  temperature error), then damped one step toward zero when volatility is
  "Large" (a volatile liquid overshoots more per unit of heat added, so a
  smaller correction avoids overcorrecting).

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
