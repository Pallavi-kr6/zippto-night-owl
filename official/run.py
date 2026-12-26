"""python official/run.py [--input FILE] [--out DIR]
Runs the official questions in official/questions.sql against the cleaned tables and writes
answers.csv (repository root), official/answers.md and official/answers.json. Does nothing if no question is loaded."""
import argparse, json, os, re, sys
from pathlib import Path
import duckdb, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser(); ap.add_argument('--input', default=str(ROOT / 'official/questions.sql'))
ap.add_argument('--out', default=None, help='directory for outputs (default: repository root and official/)')
args = ap.parse_args(); os.chdir(ROOT)

def parse(text):
    """Blocks start at '-- Q<n>: question'. '-- key: value' lines and '--   continuation' lines precede the SQL."""
    questions, cur, key = [], None, None
    for line in text.splitlines():
        m = re.match(r'--\s*(Q\d+):\s*(.*)', line)
        if m:
            cur = dict(q=m[1], question=m[2].strip(), interpretation='', limitation='', sql=[]); questions.append(cur); key = 'question'; continue
        if cur is None: continue
        k = re.match(r'--\s*(interpretation|limitation):\s*(.*)', line)
        if k: key = k[1]; cur[key] = k[2].strip(); continue
        if line.startswith('--'):
            if key and line.startswith('--  '): cur[key] = (cur[key] + ' ' + line[2:].strip()).strip()
            continue
        cur['sql'].append(line); key = None
    for c in questions: c['sql'] = '\n'.join(c['sql']).strip()
    return [c for c in questions if c['sql']]

qs = parse(Path(args.input).read_text())
if not qs:
    print('No official questions loaded in', args.input, '- nothing to do.'); sys.exit(0)

con = duckdb.connect()
for f in ['sql/01_clean.sql', 'sql/02_unit_economics.sql']:
    con.execute(Path(f).read_text())
num = lambda v: f'{v:,.2f}'.rstrip('0').rstrip('.') if isinstance(v, float) else (f'{v:,}' if isinstance(v, int) else str(v))
out = []
for c in qs:
    df = con.execute(c['sql'].rstrip(';')).df()
    rows = [[num(v) for v in r] for r in df.astype(object).values.tolist()]
    if len(rows) == 1: headline = '; '.join(f'{k} = {v}' for k, v in zip(df.columns, rows[0]))
    else: headline = f'{len(rows)} rows. First: ' + '; '.join(f'{k} = {v}' for k, v in zip(df.columns, rows[0]))
    out.append(dict(c, columns=list(df.columns), rows=rows[:25], n_rows=len(rows), answer=headline))

dest = Path(args.out) if args.out else None
csv_path = (dest or ROOT) / 'answers.csv'; md_path = (dest or ROOT / 'official') / 'answers.md'; js_path = (dest or ROOT / 'official') / 'answers.json'
for p in (csv_path, md_path, js_path): p.parent.mkdir(parents=True, exist_ok=True)
pd.DataFrame([dict(q=o['q'], question=o['question'], answer=o['answer'], query=f"official/questions.sql ({o['q']})",
                   interpretation=o['interpretation'], limitation=o['limitation']) for o in out]).to_csv(csv_path, index=False)
js_path.write_text(json.dumps(out, indent=1, default=str))
md = ['# Official business questions: answers', '', 'Queries run on the cleaned dataset described in the report (`sql/01_clean.sql`, `sql/02_unit_economics.sql`).']
for o in out:
    md += ['', f"## {o['q']}. {o['question']}", '', '**Query**', '', '```sql', o['sql'], '```', '', '**Result**', '',
           '| ' + ' | '.join(o['columns']) + ' |', '|' + '---|' * len(o['columns'])] + ['| ' + ' | '.join(r) + ' |' for r in o['rows']]
    if o['n_rows'] > 25: md.append(f"\n*First 25 of {o['n_rows']:,} rows.*")
    md += ['', f"**Interpretation.** {o['interpretation'] or 'not provided'}"]
    if o['limitation']: md += ['', f"**Limitation.** {o['limitation']}"]
md_path.write_text('\n'.join(md) + '\n'); print(f'Wrote {len(out)} answers to {csv_path} and {md_path}')
