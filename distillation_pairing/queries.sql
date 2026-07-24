-- Rule-matching queries for the distillation pairing expert system.
--
-- The idea: `available_facts` holds the (evid, lid) pairs the user has
-- supplied. A rule fires when every one of its is_premise=1 rows has a
-- matching row in available_facts. We find that by counting, per rule, how
-- many of its premises are satisfied and comparing against how many
-- premises it actually has (a correlated subquery, so it works regardless
-- of how many premises a given rule declares -- no magic numbers).

-- Two-point control: fires the matching pressure-control rule and the
-- matching two-point composition-control rule (both live in rules_two_point).
SELECT vl.evid, vl.lid, vl.description, vl.address
FROM rules_two_point r
JOIN var_labels vl ON vl.evid = r.evid AND vl.lid = r.lid
WHERE r.is_premise = 0
  AND r.rid IN (
      SELECT r2.rid
      FROM rules_two_point r2
      JOIN available_facts f ON f.evid = r2.evid AND f.lid = r2.lid
      WHERE r2.is_premise = 1
      GROUP BY r2.rid
      HAVING COUNT(*) = (
          SELECT COUNT(*) FROM rules_two_point r3
          WHERE r3.rid = r2.rid AND r3.is_premise = 1
      )
  );

-- One-point control: fires the matching pressure-control rule and the
-- matching one-point composition-control rule (both live in rules_one_point).
SELECT vl.evid, vl.lid, vl.description, vl.address
FROM rules_one_point r
JOIN var_labels vl ON vl.evid = r.evid AND vl.lid = r.lid
WHERE r.is_premise = 0
  AND r.rid IN (
      SELECT r2.rid
      FROM rules_one_point r2
      JOIN available_facts f ON f.evid = r2.evid AND f.lid = r2.lid
      WHERE r2.is_premise = 1
      GROUP BY r2.rid
      HAVING COUNT(*) = (
          SELECT COUNT(*) FROM rules_one_point r3
          WHERE r3.rid = r2.rid AND r3.is_premise = 1
      )
  );
