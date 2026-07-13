# SQL Guide

The numbered SQL files are applied by `src.warehouse` in this order:

1. `sql/01_schema.sql` removes stale tables and creates the warehouse schema.
2. `sql/20_dimensions.sql` creates dimensions after Python loads the metric catalog.
3. `sql/30_facts.sql` unpivots typed staging values into the measurement fact.
4. `sql/40_marts.sql` materializes analytical views for the dashboard and API.

The staging load is generated in Python because it has to safely inject the local CSV path into DuckDB's table function and apply the source contract. All business transformations after that are inspectable SQL.
