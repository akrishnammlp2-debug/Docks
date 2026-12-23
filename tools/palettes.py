"""Inemuri app colours: writes the photo palettes (Settings > App colours) into index.html between the PALETTES markers.
The street cat rules in index.html are the template; each palette below swaps in its own colours. Run after editing PAL or the street cat rules,
then run tools/checks/palette_test.py. page = light page, deep = night page, pop = the pale wash on urgent cards, acc = light buttons,
nacc = night buttons, x / y / z = section tints, tint = colour of the light boxes and lines (sampled from her photos; tints are mixes)."""
import re, json
from pathlib import Path
P = Path(__file__).resolve().parents[1] / 'index.html'
PAL = {
 'window': dict(name='Window light', page='#E9F1F4', deep='#1F101A', pop='#DBA274', acc='#855038', nacc='#9FC4CC', x='#A98C78', y='#86ACB6', z='#D8BE8E', tint='#9DBFC7'),
 'wing': dict(name='Wing at dusk', page='#F0EAF6', deep='#19192E', pop='#E39A6C', acc='#5D5679', nacc='#C5B9DC', x='#B07A6C', y='#978CB0', z='#EBC58E', tint='#A99CC0'),
 'booth': dict(name='Corner booth', page='#F5EEDF', deep='#19150D', pop='#78AB98', acc='#3D6656', nacc='#A9C8B5', x='#98785A', y='#9DB08F', z='#CDB47C', tint='#C2B291'),
 'neon': dict(name='City evening', page='#E7F0EF', deep='#0C1C1F', pop='#CF8E8B', acc='#34666A', nacc='#E3B0AE', x='#97A066', y='#7BA9A6', z='#CDB684', tint='#97B6B4'),
 'palm': dict(name='Palm shade', page='#F7EDE7', deep='#1E1714', pop='#C9BF6E', acc='#565E33', nacc='#CBC88F', x='#B08F81', y='#939C74', z='#C9B691', tint='#C6AFA3'),
}

h=lambda c:[int(c[i:i+2],16) for i in (1,3,5)]
def mix(a,b,t): return '#%02X%02X%02X'%tuple(round(x*(1-t)+y*t) for x,y in zip(h(a),h(b)))
def lum(c):
  v=[(x/255/12.92 if x/255<=.03928 else ((x/255+.055)/1.055)**2.4) for x in h(c)];return .2126*v[0]+.7152*v[1]+.0722*v[2]
def cr(a,b):
  a,b=sorted((lum(a),lum(b)));return (b+.05)/(a+.05)
def fit(c,bg,to,r=5.2):
  t=0
  while cr(mix(c,to,t),bg)<r and t<1:t+=.03
  return mix(c,to,min(t,1))

A0, Z0 = '/* PALETTES start (tools/palettes.py) */', '/* PALETTES end */'
src = P.read_text()
if A0 in src: src = src[:src.index(A0)] + src[src.index(Z0) + len(Z0) + 1:]
L = src.split('\n')
i1=next(i for i,l in enumerate(L) if 'v6.65 street cat palette (Apoorva' in l);i1=next(i for i in range(i1,len(L)) if L[i].startswith(':root:where([data-pal="cat"])'))
i2=next(i for i in range(i1,len(L)) if L[i].startswith('@media (prefers-color-scheme:dark)'))
i3=next(i for i in range(i2,len(L)) if L[i]=='}')
j=next(i for i,l in enumerate(L) if 'second part: the same later rules' in l)
light='\n'.join(L[i1:i2]);dark='\n'.join(L[i2:i3+1]);late='\n'.join(L[j+1:j+7])
def sub(css,m):
  m={k.upper():v for k,v in m.items()}
  css=re.sub(r'#[0-9A-Fa-f]{6}\b',lambda k:m.get(k[0].upper(),k[0]),css)
  return css
out=[]
for k,w in PAL.items():
  K='#FFFFFF';ink=mix(w['deep'],'#000000',.45);pg=w['page'];dp=w['deep'];A=w['acc'];N=w['nacc'];pop=w['pop']
  T=w['tint'];s1=mix(pg,T,.22);s2=mix(pg,T,.36);ln=mix(pg,T,.48);card=mix(pg,K,.72)
  f2=fit(mix(ink,pg,.25),s2,'#000000',6);f3=fit(mix(ink,pg,.35),s2,'#000000',5)
  heroi=fit(mix(pop,ink,.35),mix(pop,K,.68),'#000000',8)
  tx=lambda c:mix(c,K,.68);ti=lambda c:fit(c,tx(c),'#000000')
  lm={'#F4F1ED':pg,'#E9E4DE':s1,'#DDD6CE':s2,'#D2CAC1':ln,'#FAF8F5':card,'#0B090A':ink,'#463830':f2,'#5C4E45':f3,'#143D8A':A,'#DEE6F4':mix(A,K,.86),
   '#E6E1DB':tx(w['y']),'#54483F':ti(w['y']),'#F9DED4':tx(pop),'#8F3D27':ti(pop),'#DCE5F5':mix(A,K,.84),'#EADFD5':tx(w['y']),'#593C2D':ti(w['y']),'#FAE8CB':tx(w['z']),'#7A4D0C':ti(w['z']),'#F4DACF':tx(w['x']),'#863822':ti(w['x']),
   '#EFEBE6':mix(pg,K,.35),'#E3DDD6':s1,'#F9F7F4':card,'#78321F':heroi,'#E2967F':pop,'#B7AEA4':w['y'],'#F0C4B4':pop,'#C3D0EA':w['x']}
  d1=mix(dp,K,.07);d2=mix(dp,K,.14);dl=mix(dp,K,.22);cream=mix(N,K,.86);c2=mix(cream,dp,.12);c3=fit(mix(cream,dp,.2),d2,K,6.2)
  dt=lambda c:mix(dp,c,.2);di=lambda c:fit(mix(c,K,.3),dt(c),K)
  dm={'#0F0C0B':dp,'#1E1916':d1,'#2B2420':d2,'#40352E':dl,'#F1ECE7':cream,'#D6D2CE':c2,'#B7AEA4':c3,'#FAF7F4':mix(cream,K,.5),'#9DBAF2':N,'#1B2A48':dt(N),
   '#2C2622':dt(w['y']),'#CFC4B8':di(w['y']),'#3B261F':dt(pop),'#F0B09C':di(pop),'#19264A':dt(N),'#A9C2F5':di(N),'#33261D':dt(w['y']),'#DDBFA6':di(w['y']),'#392812':dt(w['z']),'#F0B862':di(w['z']),'#3B221B':dt(w['x']),'#EFA48E':di(w['x']),
   '#DDD7D0':mix(pg,dp,.08),'#CFC7BE':mix(pg,dp,.16),'#EBE6E0':mix(pg,K,.3),'#171311':mix(dp,'#000000',.2),'#A69D93':c3,'#F3BBA9':di(pop),'#E4DDD6':cream,'#0B090A':ink,'#1B3566':dt(N),'#7A4A3B':w['x'],'#593C2D':w['y']}
  l=sub(light,lm).replace('rgba(244,241,237,.88)','rgba(%d,%d,%d,.9)'%tuple(h(pg))).replace('233,228,222','%d,%d,%d'%tuple(h(s1)))
  d=sub(dark,dm).replace('rgba(15,12,11,','rgba(%d,%d,%d,'%tuple(h(dp))).replace('30,25,22','%d,%d,%d'%tuple(h(d1)))
  # late block: light sheet accents always on light sheets
  t=sub(late,{**lm,'#FBF9F6':card,'#1A1513':d1,'#0F0C0B':dp}).replace('244,241,237','%d,%d,%d'%tuple(h(pg))).replace('15,12,11','%d,%d,%d'%tuple(h(dp)))
  out.append((l+'\n'+d+'\n'+t).replace('data-pal="cat"',f'data-pal="{k}"'))

src = src.replace('</style>\n</head>', A0 + '\n' + '\n'.join(out) + '\n' + Z0 + '\n</style>\n</head>', 1)
js = ''.join(f", {k}: {{ name: '{w['name']}', dots: {json.dumps([w['acc'], w['pop'], w['y'], w['z']])} }}" for k, w in PAL.items())
src = re.sub(r"(const PALS = .*?dots: \['#0B090A'[^\]]*\] \}).*?( \};)", lambda m: m[1] + js + m[2], src, count=1)
P.write_text(src); print('palettes written:', ', '.join(PAL))
