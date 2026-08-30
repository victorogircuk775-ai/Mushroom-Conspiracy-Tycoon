import json
data=json.load(open('village_hits2.json'))
LIB, HITS = data['lib'], data['hits']
OBJ=json.load(open('objects_village.json'))          # що вже є в редакторі

# спрайт -> id редактора; якщо такого нема, заводимо новий запис
by_fr={(v['sheet'], tuple(v['fr'])): k for k,v in OBJ.items()}
extra={}
def obj_id(d):
    k=(d['sheet'], tuple(d['fr']))
    if k in by_fr: return by_fr[k]
    nid=f"vm_{d['sheet']}_{d['fr'][0]}_{d['fr'][1]}"
    extra[nid]={'name':f"Мокап {d['fr'][0]}·{d['fr'][1]}", 'sheet':d['sheet'],
                'fr':d['fr'], 'w':d['w'], 'h':d['h'],
                'cat':'village' if d['sheet']=='vbuild' else 'decor'}
    return nid

OX,OY=13,2; PAD=2
keymap={tuple(int(v) for v in k.split(',')): v2 for k,v2 in json.load(open('village_path.json')).items()}
SE={'TL':1,'T':1,'TR':0,'L':1,'C':1,'R':0,'BL':0,'B':0,'BR':0,
    'IN_SE':0,'IN_SW':1,'IN_NE':1,'IN_NW':1}
MW,MH=46,34; MAT=6
ground=[1]*(MW*MH); path=[0]*(MW*MH)
for (gx,gy),k in keymap.items():
    if SE.get(k):
        x,y=gx+PAD,gy+PAD
        if 0<=x<MW and 0<=y<MH: path[y*MW+x]=MAT
# дірки в стежці там, де її затуляв предмет: клітинка зі стежкою з обох боків — теж стежка
for _ in range(2):
    for y in range(1,MH-1):
        for x in range(1,MW-1):
            if path[y*MW+x]: continue
            if (path[y*MW+x-1] and path[y*MW+x+1]) or (path[(y-1)*MW+x] and path[(y+1)*MW+x]):
                path[y*MW+x]=MAT

objs={}
for h in sorted(HITS, key=lambda z:(-z['area'], -z['score'])):
    d=LIB[h['i']]
    tx=round((h['x']-OX-8+h['w']/2)/16)+PAD
    ty=round((h['y']-OY+h['h'])/16)-1+PAD
    if not (0<=tx<MW and 0<=ty<MH): continue
    k=f'{tx},{ty}'
    if k in objs: continue
    objs[k]=obj_id(d)

out={"version":1,"game":"mushroom-conspiracy-tycoon","w":MW,"h":MH,
     "ground":ground,"path":path,"objects":objs}
json.dump(out, open('/home/user/Mushroom-Conspiracy-Tycoon/maps/village_mockup.json','w'), ensure_ascii=False)
json.dump(extra, open('village_extra_objs.json','w'), ensure_ascii=False)
print('стежка:', sum(1 for v in path if v), '| предметів:', len(objs), '| нових записів у палітру:', len(extra))
