"""Read only public model cards. Never publish an incomplete result."""
import json, re, sys
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1] / 'docs'
URL = 'https://makerworld.com/en/collections/41402640-default-collection'

def validate(rows, total, unavailable):
    ids=set()
    for row in rows:
        m=re.fullmatch(r'https://makerworld\.com/en/models/(\d+)(?:-[^?#]*)?',row['url'])
        assert m and m[1] not in ids and row['name'].strip(), 'Invalid or duplicate model'
        ids.add(m[1])
        assert row['pic'].startswith('https://makerworld.bblmw.com/'), 'Missing preview'
        assert set(row)=={'name','pic','url'}
    assert rows and len(rows)+unavailable==total, 'Incomplete collection'

def refresh():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page()
        response=page.goto(URL,wait_until='domcontentloaded',timeout=45000)
        if not response or not response.ok or '/collections/41402640' not in page.url:
            raise RuntimeError('Collection inaccessible. Check visibility or verification.')
        page.locator('a[href*="/models/"]').first.wait_for(state='attached',timeout=25000)
        def body():
            return page.locator('body').inner_text().replace(',','')
        total=int(re.search(r'(\d+)\s+models?\b',body(),re.I)[1])
        items={}
        for _ in range(100):
            for item in page.eval_on_selector_all('a[href*="/models/"]',"""links=>links.map(a=>{
                let img=a.querySelector('img')
                return {url:a.origin+a.pathname,name:a.innerText.trim(),pic:img?.currentSrc||img?.src||''}
            })"""):
                row=items.setdefault(item['url'],dict(url=item['url'],name='',pic=''))
                if item['name']: row['name']=item['name']
                if item['pic'].startswith('https://'): row['pic']=item['pic']
            match=re.search(r'(\d+)\s+unavailable models?',body(),re.I)
            unavailable=int(match[1]) if match else 0
            if len(items)+unavailable==total and all(x['pic'] and x['name'] for x in items.values()): break
            page.keyboard.press('End')
            page.wait_for_timeout(2200)
            if 'verify you are human' in body().lower(): raise RuntimeError('Verification required')
        browser.close()
    rows=list(items.values())
    validate(rows,total,unavailable)
    old=json.loads((ROOT/'models.json').read_text())
    if len(rows)<len(old)*.8: raise RuntimeError('Large drop in count, review before replacing')
    (ROOT/'models.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    status=dict(checked=datetime.now(timezone.utc).date().isoformat(),available=len(rows),unavailable=unavailable)
    (ROOT/'status.json').write_text(json.dumps(status)+'\n')
    print(status)

if __name__=='__main__':
    if '--check' in sys.argv:
        s=json.loads((ROOT/'status.json').read_text())
        validate(json.loads((ROOT/'models.json').read_text()),s['available']+s['unavailable'],s['unavailable'])
    else: refresh()
