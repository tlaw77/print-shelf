"""Offline checks for source and release inputs. Never echo matched values."""
import json
import re
import subprocess
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl


def require(ok, message):
    if not ok:
        raise SystemExit(message)


secret = re.compile(r'gh[pousr]_[A-Za-z0-9]{24,}|github_pat_[\w]{35,}|(?:AKIA|ASIA)[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?<![A-Za-z0-9])sk-[\w-]{25,}|(?:password|api[_-]?key|access[_-]?token|client_secret)\s*[:=]\s*[\x22\x27][^\x22\x27\n]{8,}[\x22\x27]|https?://[^/\s]+:[^/\s]+@', re.I)


def check_model(row):
    if not isinstance(row, dict) or set(row) != {'name','url','pic'}:
        return False
    if not all(isinstance(v,str) and v.strip() and len(v)<=2048 and not re.search(r'[\x00-\x1f\\]',v) for v in row.values()):
        return False
    if not re.fullmatch(r'https://makerworld\.com/en/models/[0-9]+(?:-[^/?#\s]*)?',row['url']):
        return False
    pic=urlsplit(row['pic'])
    return (pic.scheme=='https' and pic.netloc=='makerworld.bblmw.com' and pic.path.startswith('/')
            and not pic.fragment and all(k=='x-oss-process' for k,v in parse_qsl(pic.query,keep_blank_values=True)))


def main():
    tracked=subprocess.check_output(['git','ls-files','-z']).decode().split('\0')
    for name in filter(None,tracked):
        f=Path(name)
        require(f.is_file() and not f.is_symlink(),'Unexpected repository entry')
        require(not re.search(r'(^|/)(\.env(?:\..*)?|PrintShelf\.json|cookies.*|id_rsa|credentials.*|.*\.(?:pem|p12|key|pfx))$',name,re.I),'Private file detected')
        require(not secret.search(f.read_text()),'Potential credential detected. Inspect locally.')
    allowed={'index.html','models.json','status.json'}
    docs=Path('docs')
    require(not docs.is_symlink() and {f.name for f in docs.iterdir()}==allowed,'Unexpected publication contents')
    for path in docs.iterdir():
        require(path.is_file() and not path.is_symlink() and not secret.search(path.read_text()),'Unsafe release input')
    status=json.loads((docs/'status.json').read_text())
    require(set(status)-{'checkedAt','reads','discovery'}=={'checked','available','unavailable'},'Unexpected status fields')
    date.fromisoformat(status['checked'])
    if 'checkedAt' in status:
        stamp=status['checkedAt']
        require(isinstance(stamp,str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ',stamp) and stamp[:10]==status['checked'],'Invalid check time')
        datetime.strptime(stamp,'%Y-%m-%dT%H:%M:%SZ')
    require(all(type(status[k]) is int and status[k]>=0 for k in ('available','unavailable')),'Invalid counts')
    rows=json.loads((docs/'models.json').read_text())
    require(isinstance(rows,list) and rows and len(rows)==status['available'],'Incomplete snapshot')
    require(all(map(check_model,rows)),'Unexpected model fields or URL')
    require(len({re.search(r'/models/(\d+)',r['url'])[1] for r in rows})==len(rows),'Duplicate model ID')
    ids={re.search(r'/models/(\d+)',r['url'])[1] for r in rows}
    reads=status.get('reads',{})
    require(isinstance(reads,dict) and set(reads)<=ids,'Unexpected model reads')
    for v in reads.values():
        require(isinstance(v,list) and len(v)==5 and all(x is None or type(x) is int and 0<=x<=cap for x,cap in zip(v,[525600,1000,10**9,10**9,10**10])),'Invalid model metrics')
    if 'discovery' in status:
        disc=status['discovery']
        require(set(disc)=={'date','items'},'Invalid discovery format')
        date.fromisoformat(disc['date'])
        items=disc['items']
        require(isinstance(items,list) and 100<=len(items)<=200,'Incomplete rankings')
        for x in items:
            require(set(x)<={'name','url','pic','by','d','l','downloads','likes','b','m','seen'} and ('d' in x or 'l' in x),'Unexpected ranking field')
            require(check_model({k:x[k] for k in ('url','pic','name')}),'Invalid discovery card')
            require(type(x['by']) is str and 0<len(x['by'])<=256,'Invalid creator')
            require(all(type(x[k]) is int and 0<=x[k]<=10**10 for k in set(x)-{'name','url','pic','by'}),'Invalid metric')
            require('downloads' in x and 'likes' in x,'Missing counts')
        require(len({x['url'].split('/models/')[1].split('-')[0] for x in items})==len(items),'Duplicate discovery ID')
        for k in ('d','l'):
            require(sorted(x[k] for x in items if k in x)==list(range(1,101)),'Missing ranks')
    for change in [{'notes':'personal'},{'star':True},{'rank':1},{'url':'javascript:void(0)'},{'pic':'https://makerworld.bblmw.com.invalid/a'},{'pic':'https://makerworld.bblmw.com/a?token=test'}]:
        require(not check_model({**rows[0],**change}),'Negative test failed')
    require(secret.search('ghp_'+'a'*36),'Credential detector self-test failed')
    require(secret.search('sk-'+'a'*32) and not secret.search('desk-'+'a'*32),'Token boundary test failed')
    print('Release checks passed for',len(rows),'public models')


if __name__=='__main__':
    main()
