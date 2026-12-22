"""Build a downloadable single-file version without exposing a public site."""
from pathlib import Path
import json

docs = Path(__file__).resolve().parents[1] / 'docs'
html = (docs/'index.html').read_text()
start = html.index('let [rows,status]=await Promise.all(')
end = html.index('\n', start)
data = [json.loads((docs/name).read_text()) for name in ('models.json', 'status.json')]
payload = json.dumps(data).replace('<', r'\u003c')
Path('PrintShelf.html').write_text(html[:start]+'let [rows,status]='+payload+html[end:].replace('Reload to see new models.', 'Download a fresh copy from GitHub Actions for new models.'))
