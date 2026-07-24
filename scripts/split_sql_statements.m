function statements = split_sql_statements(sqlFile)
% Reads a .sql file, strips full-line "--" comments, and splits the
% remainder into individual statement strings (comments are stripped
% first since a comment may itself contain an English-prose semicolon).
lines = strsplit(fileread(sqlFile), newline);
lines = lines(~startsWith(strtrim(lines), '--'));
text = strjoin(lines, newline);

statements = strsplit(text, ';');
statements = cellfun(@strtrim, statements, 'UniformOutput', false);
statements = statements(~cellfun(@isempty, statements));
end
