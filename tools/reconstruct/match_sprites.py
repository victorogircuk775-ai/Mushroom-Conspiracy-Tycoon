"""Зіставлення всіх спрайтів паку зі скріншотом мокапу."""
import json
import numpy as np
from PIL import Image
from scipy.signal import fftconvolve

V='packs/Pixel_Lands_Village/Pixel Lands Village/'
FULL=np.asarray(Image.open('shots/image-1788077349176.png').convert('RGB')).astype(np.float32)
CX0,CY0,CX1,CY1 = 61,0,669,498
shot=np.ascontiguousarray(FULL[CY0:CY1, CX0:CX1])
sheets={'vobj':np.asarray(Image.open(V+'objects.png').convert('RGBA')).astype(np.float32),
        'vbuild':np.asarray(Image.open(V+'premade_buildings.png').convert('RGBA')).astype(np.float32)}
LIB=json.load(open('village_lib.json'))

def ncc_map(img,t_rgb,t_mask):
    m=t_mask.astype(np.float32); n=m.sum()
    if n<40: return None
    mf=m[::-1,::-1]
    num=0.0; denw=0.0; dent=0.0
    for c in range(3):
        ic=img[:,:,c]
        tc=t_rgb[:,:,c]*m
        mu=tc.sum()/n
        num  = num  + (fftconvolve(ic, tc[::-1,::-1], mode='valid') - fftconvolve(ic, mf, mode='valid')*mu)
        s1   = fftconvolve(ic, mf, mode='valid')
        s2   = fftconvolve(ic*ic, mf, mode='valid')
        denw = denw + (s2 - s1*s1/n)
        dent = dent + ((t_rgb[:,:,c]**2*m).sum() - n*mu*mu)
    if dent<=1e-3: return None
    denw=np.maximum(denw, n*9.0)              # плоскі вікна не приймаємо
    r=num/(np.sqrt(denw)*np.sqrt(dent))
    return np.clip(r,-1,1)

hits=[]
for i,d in enumerate(LIB):
    sh=sheets[d['sheet']]; x,y=d['fr']; w,h=d['w'],d['h']
    if w*h<400: continue
    if h>=shot.shape[0] or w>=shot.shape[1]: continue
    t=sh[y:y+h, x:x+w]
    r=ncc_map(shot, t[:,:,:3], t[:,:,3]>200)
    if r is None: continue
    thr=0.72 if w*h>=2500 else 0.85
    ys,xs=np.nonzero(r>thr)
    for yy,xx in zip(ys,xs):
        hits.append({'i':i,'x':int(xx)+CX0,'y':int(yy)+CY0,'w':w,'h':h,
                     'score':float(r[yy,xx]),'area':w*h,'sheet':d['sheet'],'fr':d['fr']})
print('сирих збігів:', len(hits))

def residual(hh):
    sh=sheets[hh['sheet']]; x,y=hh['fr']; w,h=hh['w'],hh['h']
    t=sh[y:y+h, x:x+w]; m=t[:,:,3]>200
    win=FULL[hh['y']:hh['y']+h, hh['x']:hh['x']+w]
    if win.shape[:2]!=(h,w): return 999
    e=0.0
    for c in range(3):
        tv=t[:,:,c][m]; wv=win[:,:,c][m]
        A=np.vstack([tv,np.ones_like(tv)]).T
        sol,*_=np.linalg.lstsq(A,wv,rcond=None)
        e+=np.abs(A@sol-wv).mean()
    return e/3

hits.sort(key=lambda z:(-z['area'], -z['score']))
taken=[]
def ov(a,b):
    ix=max(0,min(a['x']+a['w'],b['x']+b['w'])-max(a['x'],b['x']))
    iy=max(0,min(a['y']+a['h'],b['y']+b['h'])-max(a['y'],b['y']))
    return ix*iy
for hh in hits:
    if any(ov(hh,t) > 0.5*min(hh['area'],t['area']) for t in taken): continue
    if residual(hh) > 18: continue
    taken.append(hh)
print('після перевірки:', len(taken))
from collections import Counter
print(Counter(f"{LIB[t['i']]['sheet']}@{tuple(LIB[t['i']]['fr'])}" for t in taken).most_common(15))
json.dump({'lib':LIB,'hits':taken}, open('village_hits2.json','w'))
