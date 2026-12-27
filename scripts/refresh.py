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

def count(s):
    m=re.fullmatch(r'([\d.]+)\s*([km]?)',s.strip().lower().replace(',',''))
    if m and m[1].replace('.','',1).isdigit():
        n=round(float(m[1])*{'':1,'k':1000,'m':1000000}[m[2]])
        if n<=10**9: return n

def profile(text):
    if re.search(r'Print Files \(0\)\s+Add the first print profile',text,re.I): return [0,0]
    section=re.split(r'Print (?:Files|Profiles?)\s*\(\d+\)',text,1,flags=re.I)
    if len(section)<2: return None
    part=re.split(r'Open in Bambu Studio|Description|Reviews',section[1],1)[0][:1800]
    m=re.search(r'(?im)^\s*(?:(\d+(?:\.\d+)?)\s*h(?:ours?)?)?\s*(?:(\d+)\s*m(?:in(?:utes?)?)?)?\s+(\d+)\s*plates?\b',part)
    if m and (m[1] or m[2]):
        n=round(float(m[1] or 0)*60)+int(m[2] or 0)
        if 0<n<=525600 and 0<int(m[3])<=1000: return [n,int(m[3])]

def enrich(page,rows):
    import time
    html=(ROOT/'index.html').read_text()
    def defaults(key):
        return json.loads(re.search('const '+key+r'=(\{[^\n]+\})',html)[1])
    times,counts=defaults('profileTimes'),defaults('community')
    prior=json.loads((ROOT/'status.json').read_text()).get('reads',{})
    reads={}
    links={}
    for row in rows:
        k=re.search(r'/models/(\d+)',row['url'])[1]
        links[k]=row['url']
        reads[k]=prior.get(k,times.get(k,[None,None])+counts.get(k,[None,None])+[None])
    cards=page.eval_on_selector_all('a[href*="/models/"]',r"""links=>links.filter(a=>a.querySelector('img')).map(a=>{
        let el=a
        for(let i=0;i<8&&el;i++,el=el.parentElement){
            if(new Set([...el.querySelectorAll('a[href*="/models/"]')].map(x=>x.pathname)).size>1)break
            let lines=el.innerText.trim().split(/\n/).map(x=>x.trim())
            if(lines.length>=3&&lines.slice(-2).every(x=>/^[\d,.]+\s*[km]?$/i.test(x)))return [a.pathname.split('/models/')[1].split('-')[0],lines.at(-2)]
        }
    }).filter(Boolean)""")
    for k,s in cards:
        if k in reads and count(s)!=None: reads[k][2]=count(s)
    start=time.monotonic()
    for k in sorted(reads,key=lambda k:(reads[k][4] or 0,bool(reads[k][0]),reads[k][3]!=None))[:24]:
        if time.monotonic()-start>210: break
        try:
            resp=page.goto(links[k],wait_until='domcontentloaded',timeout=12000)
            if not resp or resp.status in (401,403,429,503) or challenge(page):
                page.pause_fetch=True
                break
            if not resp.ok or not re.match(r'https://makerworld.com/en/models/'+k+r'\b',page.url): continue
            page.wait_for_timeout(1500)
            text=page.locator('body').inner_text(timeout=3000)
            if re.search('verify you are human|security verification|just a moment',text,re.I): break
            value=profile(text)
            if value and (value[0] or not reads[k][0]): reads[k][:2]=value
            match=re.search(r'\n([\d,. kKmM]+)\nBoost\n',text.split('Print Files (')[-1])
            if match and count(match[1]) is not None:
                reads[k][3]=count(match[1])
            reads[k][4]=int(time.time())
        except Exception:
            break
    return reads

def discover(page,old):
    import time
    start=time.monotonic()
    merged={}
    previous={v['url']:v for v in old.get('items',[])}
    for key,order in [('d','downloadCount'),('l','likeCount')]:
        url='https://makerworld.com/en/3d-models?designCreateSince=0&orderBy='+order
        resp=page.goto(url,wait_until='domcontentloaded',timeout=20000)
        if not resp or not resp.ok: raise ValueError('Catalogue unavailable')
        for _ in range(24):
            page.wait_for_timeout(1450)
            if 'verification' in page.title().lower() or 'just a moment' in page.title().lower(): raise ValueError('Verification')
            cards=page.eval_on_selector_all('a[href*="/models/"] img',r"""imgs=>imgs.map(i=>{
              let a=i.closest('a'),e=a
              while(e&&e.innerText.split('\n').length<4)e=e.parentElement
              return [a.origin+a.pathname,i.currentSrc||i.src,e?.innerText.split('\n').slice(-4)]
            }).slice(0,100)""")
            if len(cards)==100: break
            page.keyboard.press('End')
        if len(cards)!=100 or order not in page.url: raise ValueError('Incomplete ranking')
        last=10**10
        for rank,(url,pic,lines) in enumerate(cards,1):
            name,by,d,l=lines
            row=dict(url=url,pic=pic,name=name,by=by,downloads=count(d),likes=count(l))
            if not re.fullmatch(r'https://makerworld.com/en/models/\d+(-[^/?#\s]+)?',url): raise ValueError('Invalid model')
            n=row['downloads' if key=='d' else 'likes']
            if n is None or n>last*1.03: raise ValueError('Unexpected order')
            last=n
            item=merged.setdefault(url,row)
            if key in item: raise ValueError('Repeated rank')
            item[key]=rank
            for field in ('b','m','seen'):
                if field in previous.get(url,{}): item[field]=previous[url][field]
    for x in sorted(merged.values(),key=lambda x:x.get('seen',0))[:20]:
        if time.monotonic()-start>145: break
        try:
            resp=page.goto(x['url'],wait_until='domcontentloaded',timeout=10000)
            if not resp or not resp.ok or 'just a moment' in page.title().lower(): break
            page.wait_for_timeout(1600)
            body=page.locator('body').inner_text(timeout=3000)
            if re.search('verify you are human|security verification',body,re.I): break
            val=profile(body)
            if val and val[0]: x['m']=val[0]
            match=re.search(r'\n([\d,. kKmM]+)\nBoost\n',body.split('Print Files (')[-1])
            if match and count(match[1]) is not None:
                x['b']=count(match[1])
                x['seen']=int(time.time())
        except Exception:
            break
    return dict(date=datetime.now(timezone.utc).date().isoformat(),items=list(merged.values()))

def challenge(page):
    return bool(re.search(r'just a moment|verify you are human|security verification|checking your browser',
                          page.title()+' '+page.locator('body').inner_text(timeout=5000)[:1500],re.I))

def open_collection(page):
    from playwright.sync_api import TimeoutError, Error
    from email.utils import parsedate_to_datetime
    import time
    for attempt in range(3):
        wait=15*(attempt+1)
        try:
            response=page.goto(URL,wait_until='domcontentloaded',timeout=45000)
        except TimeoutError:
            reason='navigation timeout'
        except Error as error:
            if not any(x in str(error) for x in ('ERR_CONNECTION_RESET','ERR_TIMED_OUT','ERR_NETWORK_CHANGED')):
                raise RuntimeError('Collection navigation failed') from None
            reason='temporary network error'
        else:
            if not response:
                raise RuntimeError('No collection response')
            code=response.status
            print('Collection HTTP',code,'redirected',bool(response.request.redirected_from),flush=True)
            if response.headers.get('cf-mitigated')=='challenge' or challenge(page):
                raise RuntimeError('Verification required. Stopping this run.')
            if page.url.split('?')[0].rstrip('/')!=URL:
                raise RuntimeError('Unexpected collection destination')
            if response.ok:
                try:
                    page.locator('a[href*="/models/"]').first.wait_for(state='attached',timeout=25000)
                except TimeoutError:
                    raise RuntimeError('Verification required' if challenge(page) else 'No model cards found. Review collection layout or visibility.') from None
                return
            reason=f'HTTP {code}'
            if code not in (408,429,500,502,503,504):
                raise RuntimeError('Collection '+reason)
            header=response.headers.get('retry-after')
            if header:
                try:
                    wait=max(wait,int(header) if header.isdecimal() else parsedate_to_datetime(header).timestamp()-time.time())
                except (ValueError,TypeError,OverflowError):
                    break
            elif code==429:
                wait=60
        if attempt==2 or wait>90 or (reason=='HTTP 429' and attempt>=1):
            break
        print('Collection',reason,'retry in',round(wait),'seconds',flush=True)
        time.sleep(wait)
    raise RuntimeError('Collection deferred until next run: '+reason)

def refresh():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page()
        open_collection(page)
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
            if challenge(page): raise RuntimeError('Verification required')
        validate(list(items.values()),total,unavailable)
        stamp=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        try:
            reads=enrich(page,list(items.values()))
        except Exception:
            print('Keeping previous print times for matching IDs')
            prior=json.loads((ROOT/'status.json').read_text()).get('reads',{})
            ids={url.split('/models/')[1].split('-')[0] for url in items}
            reads={k:v for k,v in prior.items() if k in ids}
        disc=json.loads((ROOT/'status.json').read_text()).get('discovery')
        try:
            if not getattr(page,'pause_fetch',False) and not challenge(page):
                disc=discover(page,disc or {})
        except Exception:
            print('Retaining previous discovery lists')
        browser.close()
    rows=list(items.values())
    validate(rows,total,unavailable)
    old=json.loads((ROOT/'models.json').read_text())
    if len(rows)<len(old)*.8: raise RuntimeError('Large drop in count, review before replacing')
    (ROOT/'models.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    status=dict(reads=reads,checked=stamp[:10],checkedAt=stamp,available=len(rows),unavailable=unavailable)
    if disc: status['discovery']=disc
    (ROOT/'status.json').write_text(json.dumps(status)+'\n')
    print('Available',len(rows),'with print times',sum(bool(v[0]) for v in reads.values()))

if __name__=='__main__':
    if '--check' in sys.argv:
        s=json.loads((ROOT/'status.json').read_text())
        validate(json.loads((ROOT/'models.json').read_text()),s['available']+s['unavailable'],s['unavailable'])
    else: refresh()
