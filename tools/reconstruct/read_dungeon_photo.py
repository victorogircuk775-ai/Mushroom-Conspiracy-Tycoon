"""Розбирає фото данжеона на клітинки: підлога, стіна, кислота, порожнеча.

Пак інший, тож зіставляти спрайти немає сенсу — але сама розкладка читається
з кольору. У фото чотири помітні родини кольорів: світлий синювато-сірий
(підлога), темніший синювато-сірий (стіна), бірюза (кислота) і майже чорне
(порожнеча за межами кімнат). Предмети зверху не заважають: рахуємо лише
пікселі цих чотирьох родин.
"""
from PIL import Image
import numpy as np

FLOOR, WALL, ACID, VOID, OTHER = 0, 1, 2, 3, 4
NAMES = ".#~ o"

def classify(a):
    """Кожен піксель — в одну з родин."""
    a = a.astype(np.int16)
    r, g, b = a[:,:,0], a[:,:,1], a[:,:,2]
    lum = (r+g+b)/3
    neutral = (np.abs(r-g) < 12) & (np.abs(g-b) < 12)
    teal = (g > r+40) & (g > 55)
    void = neutral & (lum < 28)
    bluish = (b > r+14) & ~teal & ~void
    dark = bluish & (lum < 62)          # темний розчин між цеглинами
    return teal, void, bluish, dark

def tiles(a, T=16, wall_thr=0.17):
    """Клітинка — за тим, чого в ній більше.

    Стіну від підлоги колір сам по собі не відрізняє: цегла стіни того ж
    відтінку, що й підлога. Відрізняє її ТЕКСТУРА — темний розчин між
    цеглинами. У підлоги таких пікселів 0-13%, у стіни 19-45%.
    """
    teal, void, bluish, dark = classify(a)
    H, W = teal.shape
    NY, NX = H//T, W//T
    grid = np.full((NY, NX), OTHER, np.uint8)
    for ty in range(NY):
        for tx in range(NX):
            sl = (slice(ty*T, ty*T+T), slice(tx*T, tx*T+T))
            nt, nv, nb = int(teal[sl].sum()), int(void[sl].sum()), int(bluish[sl].sum())
            if nt >= nb and nt >= nv and nt > 40: grid[ty,tx] = ACID
            elif nv >= nb and nv > 40:            grid[ty,tx] = VOID
            elif nb > 40:
                grid[ty,tx] = WALL if dark[sl].sum()/nb > wall_thr else FLOOR
    return grid

if __name__ == "__main__":
    a = np.asarray(Image.open('shots/image-1788077371004.png').convert('RGB'))
    g = tiles(a)
    print(f'сітка {g.shape[1]}x{g.shape[0]};  . підлога   # стіна   ~ кислота   (пробіл) порожньо')
    print('    ' + ''.join(str(i%10) for i in range(g.shape[1])))
    for y in range(g.shape[0]):
        print(f'{y:3d} ' + ''.join(NAMES[v] for v in g[y]))
    np.save('dg_grid.npy', g)
