-- Rule-matching query for the tank control-action expert system.
--
-- Every rule has exactly 5 premises (level error, temperature error, rate of
-- level error, rate of temperature error, volatility) and 2 conclusions
-- (inlet valve position change, heat change), so a single query returns
-- both control actions for the current facts.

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
