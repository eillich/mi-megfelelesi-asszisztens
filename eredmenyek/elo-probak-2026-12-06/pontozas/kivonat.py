import json,re,sys,glob
KULCS=['felhasznalasi_cel','hozzaferes_modja','eszkoz_szallitoja','elofizetesi_konstrukcio','kimenet_felhasznalasa','erintett_szemelyek','generalt_tartalom','kozvetlen_interakcio','szemelyekrol_szolo_dontes']
import os
base=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..') + '/'
runs=[('T10-A','v0'),('T10-A2','v0'),('T10-B','v0'),('T10-A2v1','v1'),('T05-A','v0'),('T05-A2','v0'),('T05-B','v0'),('T05-A2v1','v1'),('T19-A2','v1')]
for r,v in runs:
  d=json.load(open(base+f'ugyek/{r}.json'))
  ml=d['modell_naplo']
  tok={k:sum(m.get('hasznalat',{}).get(k,0) for m in ml) for k in ['bemenet','gyorsitotar_olvasas','gyorsitotar_iras','kimenet']}
  b=d['beszelgetes']; 
  if 'a2_uzenetek' in b: q=sum(1 for m in b['a2_uzenetek'] if m.get('kerdes_eszkoz') and m.get('megjelenites'))
  elif 'a_uzenetek' in b: q=sum(1 for m in b['a_uzenetek'] if m['role']=='assistant')
  else: q=sum(1 for k,l in d['lepesek'].items() if l.get('ugyfel_valasza') and not str(l.get('ugyfel_valasza')).startswith('[levezet'))
  print('=====',r,v,'| hivas',len(ml),'ervtelen',sum(not m['ervenyes'] for m in ml),'| kerdes~',q,'| tok',tok)
  print(' vallalkozas:', {k:(d['mezok'][k]['allapot'],d['mezok'][k].get('ertek')) for k in ['korabbi_intezkedes','emberekrol_dontes','automatizalt_mukodes']})
  ter=[k for k,l in d['lepesek'].items() if re.search(r'/2\.(\d+)$',k)]
  print(' terulet lepesek:', sorted(set(re.sub(r'^.*/','',k) for k in ter)))
  for e in d['esetek']:
    m=e['mezok']; st=[m[k]['allapot'][:6] for k in KULCS]
    kit=sum(1 for k in KULCS if m[k]['allapot'] in('megvalaszolt','nem_tudja','nem_vonatkozik'))
    print('  ',e['eset_id'],e['hasznalat_allapota'],e.get('feltarasi_terulet'),'|',str(m['eszkoz_neve']['ertek'])[:40],'|',str(m['felhasznalasi_cel']['ertek'])[:60],'| kulcs',kit,'/9',st)
  mk=open(base+f'{v}/munkaanyag-{r}.md',encoding='utf-8').read()
  for l in mk.splitlines():
    if re.match(r'^- \*\*(Vállalkozásszintű|.*)\*\* \(',l) or l.startswith('- **Vállalkozásszintű'): print('   J:',l[:170])
    if l.startswith('| ') and re.match(r'^\| \d+ \|',l): print('   NY:',l[:230])
    if l.startswith('- ['): print('   T:',l[:150])
