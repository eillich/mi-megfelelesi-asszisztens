import json,re
import os
base=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ugyek') + '/'
def norm(s): return ' '.join(re.sub(r'[^\w]+',' ',str(s).casefold()).split())
for r in ['T10-A','T10-A2','T10-B','T10-A2v1','T05-A','T05-A2','T05-B','T05-A2v1','T19-A2']:
  d=json.load(open(base+r+'.json')); b=d['beszelgetes']
  if 'a2_uzenetek' in b: ans=[m['ugyfel_szoveg'] for m in b['a2_uzenetek'] if m.get('ugyfel_szoveg')]
  elif 'a_uzenetek' in b: ans=[m['content'] if isinstance(m['content'],str) else ' '.join(x.get('text','') or str(x.get('content','')) for x in m['content']) for m in b['a_uzenetek'] if m['role']=='user']
  else: ans=[l.get('ugyfel_valasza') or '' for l in d['lepesek'].values()]
  corpus=norm(' '.join(map(str,ans)))
  bad=[]
  def chk(where,m):
    if m.get('allapot')!='megvalaszolt': return
    uv=m.get('ugyfel_valasza')
    if uv is None: bad.append((where,'NINCS ügyfélválasz',m.get('ertek'))); return
    for part in re.split(r'\s*\|\s*',str(uv)):
      p=re.sub(r'^\[[^\]]*\]\s*','',part) if not part.startswith('[levezet') else ''
      if part.startswith('[levezet') or not p: continue
      if norm(p) not in corpus: bad.append((where,p[:90]))
  for k,m in d['mezok'].items(): chk('V.'+k,m)
  for e in d['esetek']:
    for k,m in e['mezok'].items(): chk(e['eset_id']+'.'+k,m)
  print('==',r,len(bad)); [print('   ',x) for x in bad]
