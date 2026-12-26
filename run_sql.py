"""Run the SQL layer alone:  python run_sql.py [--save zippto.duckdb]
Builds the cleaning and fact tables, then prints every summary in sql/03_summaries.sql."""
import os, sys
from pathlib import Path
import duckdb
os.chdir(Path(__file__).resolve().parent)
con = duckdb.connect(sys.argv[2] if '--save' in sys.argv else ':memory:')
for f in ['sql/01_clean.sql', 'sql/02_unit_economics.sql']:
    con.execute(open(f).read())
for block in open('sql/03_summaries.sql').read().split('-- name: ')[1:]:
    name, sql = block.split('\n', 1)
    print(f'\n== {name.strip()}'); print(con.execute(sql.split(';')[0]).df().to_string(index=False))
