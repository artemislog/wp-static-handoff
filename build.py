"""Offline rehearsal. Python 3.10+. Never fetch, authenticate or deploy."""
import json, re, sys
from pathlib import Path
from html import escape
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

def check(ok, why):
    if not ok:
        raise ValueError(why)

def route(p):
    check(isinstance(p,str) and re.fullmatch(r'/(?:[\w-]+/)*',p), 'invalid directory path')
    check(not p.startswith('/__/'), 'reserved path')
    return p

def compile_site(rows, origin):
    check(re.fullmatch(r'https://[a-z0-9.-]+',origin) and '..' not in origin,'HTTPS origin only')
    paths, ids, aliases = set(), {}, {}
    for r in rows:
        p = route(r['path'])
        check(p not in paths and r['title'].strip() and r['paragraphs'], 'duplicate or empty page')
        paths.add(p)
        if 'id' in r:
            n = str(r['id'])
            check(re.fullmatch('[1-9][0-9]*',n) and n not in ids and p!='/', 'invalid ID')
            ids[n]=p
        for old in r.get('old',[]):
            check(route(old) not in aliases, 'duplicate redirect')
            aliases[old]=p
    check('/' in paths and not paths.intersection(aliases),'missing root or redirect loop')
    files={}
    sitemap=ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for r in rows:
        p=r['path']
        title=escape(r['title'])
        body=''.join('<p>'+escape(t)+'</p>' for t in r['paragraphs'])
        for label,link in r.get('links',[]):
            check(link in paths,'broken internal link')
            body+='<p><a href="'+escape(link)+'">'+escape(label)+'</a></p>'
        script='<script defer src="/ids.js"></script>' if p=='/' else ''
        files['public'+p+'index.html']=(
            '<!doctype html><html lang="ja"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{title}</title><link rel="canonical" href="{origin+p}">{script}'
            f'<main><h1>{title}</h1>{body}</main></html>')
        ET.SubElement(ET.SubElement(sitemap,'url'),'loc').text=origin+p
    files['public/sitemap.xml']=ET.tostring(sitemap,encoding='unicode')
    files['public/ids.js']=('const paths='+json.dumps(ids)+';\n'
        'const q=new URLSearchParams(location.search);\n'
        'const id=q.get("p")||q.get("page_id");\n'
        'if(Object.hasOwn(paths,id))location.replace(paths[id]+location.hash);\n')
    files['public/404.html']='<!doctype html><meta charset="utf-8"><title>404</title><a href="/">トップへ</a>'
    hosting={'public':'public','ignore':['**/.*'],'headers':[{'source':'**','headers':[
        {'key':'X-Robots-Tag','value':'noindex'},{'key':'X-Content-Type-Options','value':'nosniff'}]}],
        'redirects':[{'source':s,'destination':d,'type':301} for s,d in aliases.items()]}
    files['firebase.json']=json.dumps({'hosting':hosting},indent=2,ensure_ascii=False)
    return files

if __name__=='__main__':
    check(len(sys.argv)==3,'python build.py https://example.org fresh-directory')
    files=compile_site(json.loads(Path('content/pages.json').read_text('utf8')),sys.argv[1])
    dest=Path(sys.argv[2])
    dest.mkdir()
    for name,body in files.items():
        f=dest/name
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_text(body,encoding='utf8')
    print(len(files),'files / preview only')
