-- One line per table: schema.table, row count and the SHA-256 of all its rows (rows as text, sorted). Run with psql on the source
-- (before and after the dump) and on the target (after the restore); the outputs must be byte-identical (Codex review R-44).
\set ON_ERROR_STOP on
\set QUIET on
SET TimeZone = 'UTC';
SET DateStyle = 'ISO, YMD';
SET IntervalStyle = 'postgres';
SET extra_float_digits = 3;
SET bytea_output = 'hex';
SELECT format(
  'SELECT %L || '' '' || count(*) || '' '' || encode(sha256(convert_to(coalesce(string_agg(t::text, chr(10) ORDER BY t::text), ''''), ''UTF8'')), ''hex'') FROM %I.%I t',
  table_schema || '.' || table_name, table_schema, table_name)
FROM information_schema.tables
WHERE table_type = 'BASE TABLE' AND table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY table_schema, table_name
\gexec
