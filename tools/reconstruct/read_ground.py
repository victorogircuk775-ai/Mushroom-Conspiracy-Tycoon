"""Відновлення мокапу: спершу підлога, далі предмети — по одному, кожен раз
беремо той, що найбільше зменшує різницю з оригіналом.

Просте зіставлення шаблонів тут не працює: дрібний надгробок 14x14 — це
сіра пляма, і вона «збігається» з краєм даху, з каменем, з чим завгодно.
Тому ставимо предмет лише тоді, коли він пояснює пікселі, яких ще ніхто
не пояснив.
"""
import json
import numpy as np
from PIL import Image

V='packs/Pixel_Lands_Village/Pixel Lands Village/'
shot=np.asarray(Image.open('shots/image-1788077349176.png').convert('RGB')).astype(np.float32)
H,W,_=shot.shape
OX,OY=13,2
gr=np.asarray(Image.open(V+'ground.png').convert('RGBA')).astype(np.float32)
sheets={'vbuild':np.asarray(Image.open(V+'premade_buildings.png').convert('RGBA')).astype(np.float32),
        'vobj':  np.asarray(Image.open(V+'objects.png').convert('RGBA')).astype(np.float32)}

# --- поправка кольору: скріншот знято з іншим кольоровим профілем ---
# підбираємо поканальну пряму по великій ділянці трави
def fit_shift():
    a=[]; b=[]
    g=gr[0*16:16, 6*16:7*16]                       # тайл трави з паку
    for ty in range(2, 26):
        for tx in range(2, 40):
            win=shot[OY+ty*16:OY+ty*16+16, OX+tx*16:OX+tx*16+16]
            if win.shape[:2]!=(16,16): continue
            a.append(g[:,:,:3].reshape(-1,3)); b.append(win.reshape(-1,3))
    return None
KEYS={'TL':(5,9),'T':(6,9),'TR':(7,9),'L':(5,10),'C':(6,10),'R':(7,10),
      'BL':(5,11),'B':(6,11),'BR':(7,11),
      'IN_SE':(8,9),'IN_SW':(9,9),'IN_NE':(8,10),'IN_NW':(9,10)}
GRASS=[(6,0),(7,0),(8,0),(9,0),(10,0),(11,0),(12,0),(13,0),(12,1),(13,1)]

def ncc(a,b,m):
    av,bv=a[m],b[m]
    av=av-av.mean(0); bv=bv-bv.mean(0)
    na,nb=np.sqrt((av**2).sum()),np.sqrt((bv**2).sum())
    return float((av*bv).sum()/(na*nb)) if na>1e-6 and nb>1e-6 else 0.0

NX,NY=(W-OX)//16,(H-OY)//16
base=np.zeros_like(shot); keymap={}
for ty in range(NY):
    for tx in range(NX):
        win=shot[OY+ty*16:OY+ty*16+16, OX+tx*16:OX+tx*16+16]
        if win.shape[:2]!=(16,16): continue
        best=(0.0,None,None)
        for k,(a,b) in KEYS.items():
            t=gr[b*16:b*16+16, a*16:a*16+16]; m=t[:,:,3]>200
            if m.sum()<40: continue
            v=ncc(win,t[:,:,:3],m)
            if v>best[0]: best=(v,k,(a,b))
        gbest=(0.0,None)
        for (a,b) in GRASS:
            t=gr[b*16:b*16+16, a*16:a*16+16]
            v=-np.abs(win-t[:,:,:3]).mean()
            if gbest[1] is None or v>gbest[0]: gbest=(v,(a,b))
        a,b=gbest[1]
        base[OY+ty*16:OY+ty*16+16, OX+tx*16:OX+tx*16+16]=gr[b*16:b*16+16,a*16:a*16+16][:,:,:3]
        if best[0]>0.85:
            keymap[(tx,ty)]=best[1]
            a,b=best[2]
            t=gr[b*16:b*16+16, a*16:a*16+16]; m=t[:,:,3]>200
            reg=base[OY+ty*16:OY+ty*16+16, OX+tx*16:OX+tx*16+16]
            reg[m]=t[:,:,:3][m]
json.dump({f'{k[0]},{k[1]}':v for k,v in keymap.items()}, open('village_path.json','w'))
print('стежка: клітинок', len(keymap))
np.save('village_base.npy', base)
print('база збережена; середня різниця з оригіналом', float(np.abs(shot-base).mean()))
