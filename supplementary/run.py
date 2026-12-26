"""python supplementary/run.py  -> supplementary/answers.md"""
import os
from pathlib import Path
import duckdb
os.chdir(Path(__file__).resolve().parents[1])
con = duckdb.connect()
for f in ['sql/01_clean.sql', 'sql/02_unit_economics.sql']:
    con.execute(open(f).read())
out = ['# Supplementary analysis: 12 questions', '',
       '**Independently developed. These are not the official assignment questions.** Queries: `questions.sql`.']
for block in open('supplementary/questions.sql').read().split('-- name: ')[1:]:
    title, sql = block.split('\n', 1)
    df = con.execute(sql.split(';')[0]).df()
    fmt = lambda v: f'{v:,.0f}' if isinstance(v, float) and v.is_integer() else (f'{v:,}' if isinstance(v, (int, float)) else str(v))
    rows = [[fmt(v) for v in r] for r in df.astype(object).values.tolist()]
    out += ['', f'## {title.strip()}', '', '| ' + ' | '.join(df.columns) + ' |', '|' + '---|'*len(df.columns)]
    out += ['| ' + ' | '.join(r) + ' |' for r in rows]
Path('supplementary/answers.md').write_text('\n'.join(out) + '\n')
