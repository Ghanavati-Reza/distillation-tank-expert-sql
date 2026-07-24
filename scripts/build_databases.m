function build_databases()
% Builds distillation_pairing.db and tank_control.db (SQLite) from the
% schema.sql/data.sql files checked into this repo. Safe to re-run: each
% database is deleted and recreated from scratch.

here = fileparts(mfilename('fullpath'));
repoRoot = fileparts(here);

build_one(fullfile(repoRoot,'distillation_pairing'), 'distillation_pairing.db');
build_one(fullfile(repoRoot,'tank_control'), 'tank_control.db');
end

function build_one(folder, dbName)
dbPath = fullfile(folder, dbName);
if isfile(dbPath)
    delete(dbPath);
end

conn = sqlite(dbPath, 'create');
cleanup = onCleanup(@() close(conn));

run_statements(conn, fullfile(folder,'schema.sql'));
run_statements(conn, fullfile(folder,'data.sql'));

fprintf('Built %s\n', dbPath);
end

function run_statements(conn, sqlFile)
statements = split_sql_statements(sqlFile);
for i = 1:numel(statements)
    execute(conn, statements{i});
end
end
