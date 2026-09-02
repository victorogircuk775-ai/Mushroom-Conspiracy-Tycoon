using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Tilemaps;

/// <summary>
/// Збирає сцену з мапи, збереженої редактором мап (Data/Maps/*.json).
///
/// Мапа — це шари чисел і список речей:
///   ground[i]  0 = вода, 1 трава, 2 пісок, 3 вулкан, 4 лава, 5 лід
///   path[i]    0 = нічого, інакше номер матеріалу з Data/paths.json
///   wall[i]    0 = нічого, інакше номер стіни з Data/walls.json
///   wallh[i]   висота лиця стіни в блоках
///   objects    список {x, y, key}
///
/// ТРИ РІЗНІ автотайли, і плутати їх не можна.
///
/// 1. Земля — за сусідами самої клітинки: дивимось, з яких боків вода, і
///    беремо відповідний край чи кут. Звичайні дев'ять фрагментів.
///
/// 2. Стежка — по ВЕРШИНАХ. У Pixel Lands перехід намальований через
///    середину тайла, тож тайл описує не клітинку, а точку, де сходяться
///    чотири клітинки. Тому маска збирається з чотирьох клітинок навколо
///    вершини, а весь шар зсунутий на пів клітинки вгору й вліво. Без
///    цього зсуву стежка виглядає розваленою.
///
/// 3. Підлоги данжеона — взагалі без автотайлу, суцільна заливка по
///    клітинці: краї їм малює не перехід, а стіни, покладені зверху.
///
/// Стіна — два шари: верх по вершинах (як стежка) і лице, що звисає вниз
/// на wallh блоків там, де під стіною порожньо. Лице намальоване трьома
/// рядами — карниз, повторюваний середній, основа, — тому стіна може бути
/// якої завгодно висоти.
///
/// Осі. У грі Y росте ВНИЗ, в Unity ВГОРУ. Клітинка гри (x, y) лягає в
/// клітинку Unity (x, -y-1): так їхні нижні краї збігаються.
/// </summary>
public static class MapBuilder
{
    const string Root = "Assets/MushroomImport";
    const int    PPU  = 16;
    const int    TILE = 16;

    // ── розбір JSON ──────────────────────────────────────────────────────
    [System.Serializable] class MapObj  { public int x, y, rot; public bool flip; public string key; }
    [System.Serializable] class MapFile
    {
        public int w, h;
        public int[] ground, path, wall, wallh;
        public MapObj[] objects;
    }
    [System.Serializable] class PathDef { public int index; public string name, sheet; public bool solid; }
    [System.Serializable] class WallDef { public int index; public string name, sheet; }
    [System.Serializable] class GroundDef { public int index; public string name, sheet, water; }
    [System.Serializable] class ObjDef  { public string key, sheet, name; public int w, h; }

    [System.Serializable] class PathList   { public PathDef[]   items; }
    [System.Serializable] class WallList   { public WallDef[]   items; }
    [System.Serializable] class GroundList { public GroundDef[] items; }
    [System.Serializable] class ObjList    { public ObjDef[]    items; }

    // маска чотирьох клітинок навколо вершини: NW=8, NE=4, SW=2, SE=1
    static readonly string[] ByMask =
    {
        null,    "TL",    "TR",    "T",
        "BL",    "L",     "C",     "IN_NW",
        "BR",    "C",     "R",     "IN_NE",
        "B",     "IN_SW", "IN_SE", "C"
    };


    /// <summary>
    /// Доступ до шарів мапи з перевіркою меж. Окремим класом, а не
    /// локальними функціями: так його видно з інших методів, і код
    /// компілюється будь-яким компілятором, а не тільки найновішим.
    /// </summary>
    class Cells
    {
        readonly MapFile m;
        public Cells(MapFile map) { m = map; }

        int At(int[] a, int x, int y)
        {
            if (a == null || a.Length != m.w * m.h) return 0;
            if (x < 0 || y < 0 || x >= m.w || y >= m.h) return 0;
            return a[y * m.w + x];
        }

        public int  Ground(int x, int y) { return At(m.ground, x, y); }
        public bool IsLand(int x, int y) { return At(m.ground, x, y) != 0; }
        public int  Path  (int x, int y) { return At(m.path,   x, y); }
        public int  Wall  (int x, int y) { return At(m.wall,   x, y); }
        public int  WallH (int x, int y) { int h = At(m.wallh, x, y); return h > 0 ? h : 3; }
    }

    static Dictionary<string, Sprite>   _sprites;
    static Dictionary<string, TileBase> _tiles;

    [MenuItem("Tools/Mushroom/2. Зібрати мапу…")]
    public static void Run()
    {
        string f = EditorUtility.OpenFilePanel("Мапа", Root + "/Data/Maps", "json");
        if (string.IsNullOrEmpty(f)) return;
        Build(JsonUtility.FromJson<MapFile>(File.ReadAllText(f)),
              Path.GetFileNameWithoutExtension(f));
    }

    static T Load<T>(string file) =>
        JsonUtility.FromJson<T>(File.ReadAllText($"{Root}/Data/{file}"));

    static void Build(MapFile m, string mapName)
    {
        _sprites = LoadSprites();
        _tiles   = new Dictionary<string, TileBase>();

        var paths  = Index(Load<PathList>("paths.json").items,   p => p.index);
        var walls  = Index(Load<WallList>("walls.json").items,   w => w.index);
        var lands  = Index(Load<GroundList>("ground.json").items, g => g.index);
        var objDef = new Dictionary<string, ObjDef>();
        foreach (var o in Load<ObjList>("objects.json").items) objDef[o.key] = o;

        var root = new GameObject("Map_" + mapName);
        Undo.RegisterCreatedObjectUndo(root, "Зібрати мапу");
        var gridGo = new GameObject("Grid");
        gridGo.transform.SetParent(root.transform);
        gridGo.AddComponent<Grid>().cellSize = Vector3.one;   // 16 px = 1 юніт

        var c = new Cells(m);

        var water  = Layer(gridGo, "0_Water",  -110, Vector3.zero);
        var ground = Layer(gridGo, "1_Ground", -105, Vector3.zero);
        var floor  = Layer(gridGo, "2_Floor",  -100, Vector3.zero);
        var wallFace = Layer(gridGo, "5_WallFace", -80, Vector3.zero);

        // окремий шар на кожен матеріал: у клітинку Tilemap лягає лише
        // один тайл, а матеріали в грі накладаються один на одного
        var pathLayer = new Dictionary<int, Batch>();
        var wallLayer = new Dictionary<int, Batch>();

        int nGround = 0, nWater = 0, nFloor = 0, nPath = 0, nWallTop = 0, nWallFace = 0;

        // ── земля й вода ────────────────────────────────────────────────
        for (int y = 0; y < m.h; y++)
        for (int x = 0; x < m.w; x++)
        {
            var cell = new Vector3Int(x, -y - 1, 0);
            int k = c.Ground(x, y);

            if (k != 0 && lands.TryGetValue(k, out var g))
            {
                var t = GetTile($"{g.sheet}_{GroundKey(c.IsLand, x, y)}");
                if (t != null) { ground.SetTile(cell, t); nGround++; }
            }
            else
            {
                var t = GetTile($"{WaterSheet(lands, c.Ground, x, y)}_{((x * 7 + y * 13) & 3) * 4}");
                if (t != null) { water.SetTile(cell, t); nWater++; }
            }

            // суцільні підлоги данжеона: по клітинці, без автотайлу
            int p = c.Path(x, y);
            if (p != 0 && paths.TryGetValue(p, out var pd) && pd.solid)
            {
                var t = GetTile($"path{p}_C");
                if (t != null) { floor.SetTile(cell, t); nFloor++; }
            }
        }

        // ── стежка: обходимо ВЕРШИНИ, тому меж на одну більше ───────────
        for (int y = 0; y <= m.h; y++)
        for (int x = 0; x <= m.w; x++)
        {
            int c0 = c.Path(x - 1, y - 1), c1 = c.Path(x, y - 1),
                c2 = c.Path(x - 1, y),     c3 = c.Path(x, y);
            if ((c0 | c1 | c2 | c3) == 0) continue;

            foreach (int mat in Materials(c0, c1, c2, c3))
            {
                if (!paths.TryGetValue(mat, out var pd) || pd.solid) continue;
                int mask = (c0 == mat ? 8 : 0) | (c1 == mat ? 4 : 0)
                         | (c2 == mat ? 2 : 0) | (c3 == mat ? 1 : 0);
                string key = ByMask[mask];
                if (key == null) continue;
                var t = GetTile($"path{mat}_{key}");
                if (t == null) continue;
                // нижчий матеріал лягає першим, тож і шар нижчий
                if (!pathLayer.TryGetValue(mat, out var lay))
                    pathLayer[mat] = lay = Layer(gridGo, $"3_Path_{mat}", -95 + mat,
                                                 new Vector3(-0.5f, 0.5f, 0f));
                lay.SetTile(new Vector3Int(x, -y, 0), t);
                nPath++;
            }
        }

        // ── верх стіни: так само по вершинах ────────────────────────────
        for (int y = 0; y <= m.h; y++)
        for (int x = 0; x <= m.w; x++)
        {
            int c0 = c.Wall(x - 1, y - 1), c1 = c.Wall(x, y - 1),
                c2 = c.Wall(x - 1, y),     c3 = c.Wall(x, y);
            if ((c0 | c1 | c2 | c3) == 0) continue;

            foreach (int kind in Materials(c0, c1, c2, c3))
            {
                if (!walls.ContainsKey(kind)) continue;
                int mask = (c0 == kind ? 8 : 0) | (c1 == kind ? 4 : 0)
                         | (c2 == kind ? 2 : 0) | (c3 == kind ? 1 : 0);
                string key = ByMask[mask];
                if (key == null) continue;
                // низу в наборі немає — там кладемо суцільний верх,
                // усе одно його закриє лицьова стінка
                var t = GetTile($"wall{kind}_{key}") ?? GetTile($"wall{kind}_C");
                if (t == null) continue;
                if (!wallLayer.TryGetValue(kind, out var lay))
                    wallLayer[kind] = lay = Layer(gridGo, $"4_WallTop_{kind}", -90 + kind,
                                                  new Vector3(-0.5f, 0.5f, 0f));
                lay.SetTile(new Vector3Int(x, -y, 0), t);
                nWallTop++;
            }
        }

        // ── лице стіни: звисає вниз там, де під стіною порожньо ─────────
        // Йдемо згори вниз, щоб нижчі ряди лягали пізніше й перекривали.
        for (int y = 0; y < m.h; y++)
        for (int x = 0; x < m.w; x++)
        {
            int kind = c.Wall(x, y);
            if (kind == 0 || !walls.ContainsKey(kind)) continue;
            if (c.Wall(x, y + 1) == kind) continue;      // під нами теж стіна

            int h = Mathf.Clamp(c.WallH(x, y), 1, 8);
            for (int i = 0; i < h; i++)
            {
                int row = h == 1 ? 2 : (i == 0 ? 0 : (i == h - 1 ? 2 : 1));
                var t = GetTile($"wall{kind}_f{row}");
                if (t == null) continue;
                wallFace.SetTile(new Vector3Int(x, -y - 1 - i, 0), t);
                nWallFace++;
            }
        }

        // ── речі ─────────────────────────────────────────────────────────
        var objRoot = new GameObject("Objects");
        objRoot.transform.SetParent(root.transform);

        int nObj = 0, missing = 0;
        if (m.objects != null)
        {
            foreach (var o in m.objects)
            {
                if (string.IsNullOrEmpty(o.key)) continue;
                if (!_sprites.TryGetValue(o.key, out var sp)) { missing++; continue; }

                objDef.TryGetValue(o.key, out var def);
                float inset = WallInset(c.Wall(o.x, o.y), c.WallH(o.x, o.y), def != null ? def.h : 0);

                var go = new GameObject(o.key);
                go.transform.SetParent(objRoot.transform);
                go.transform.localPosition =
                    new Vector3(o.x + 0.5f, -o.y - 1f - inset / TILE, 0f);
                if (o.flip) go.transform.localScale = new Vector3(-1f, 1f, 1f);
                if (o.rot != 0) go.transform.localRotation = Quaternion.Euler(0, 0, -90f * o.rot);

                var sr = go.AddComponent<SpriteRenderer>();
                sr.sprite = sp;
                sr.sortingOrder = (o.y + 1) * PPU;   // хто нижче, той спереду
                nObj++;
            }
        }

        water.Flush(); ground.Flush(); floor.Flush(); wallFace.Flush();
        foreach (var l in pathLayer.Values) l.Flush();
        foreach (var l in wallLayer.Values) l.Flush();

        Selection.activeGameObject = root;
        Debug.Log($"Мапа «{mapName}» {m.w}x{m.h}: земля {nGround}, вода {nWater}, " +
                  $"підлога {nFloor}, стежка {nPath}, верх стін {nWallTop}, " +
                  $"лице стін {nWallFace}, речей {nObj}" +
                  (missing > 0 ? $". Не знайшов спрайтів: {missing} — зроби «1. Нарізати аркуші»." : "."));
    }

    /// <summary>
    /// Наскільки опустити річ, покладену на стіну. Без цього вікно стоїть
    /// основою на верхній межі клітинки й виглядає так, ніби висить НАД
    /// стіною. А має бути в ній: стіна ж малюється лицем УНИЗ від своєї
    /// клітинки. Вікно сідає на середину, двері — на самий низ (їхня
    /// власна висота це й дає).
    /// </summary>
    static float WallInset(int wall, int height, int objH)
    {
        if (wall == 0) return 0f;
        int hw = Mathf.Max(1, height);
        if (hw < 2) return 0f;
        return Mathf.Min(hw * TILE / 2f + objH / 2f - TILE, (hw - 1) * TILE);
    }

    /// Які матеріали трапляються серед чотирьох клітинок, знизу вгору.
    static List<int> Materials(int a, int b, int c, int d)
    {
        var seen = new List<int>();
        foreach (int v in new[] { a, b, c, d })
            if (v != 0 && !seen.Contains(v)) seen.Add(v);
        seen.Sort();
        return seen;
    }

    // ── земля: дев'ять фрагментів за сусідами клітинки ──────────────────
    static string GroundKey(System.Func<int, int, bool> g, int x, int y)
    {
        bool n = !g(x, y - 1), s = !g(x, y + 1), w = !g(x - 1, y), e = !g(x + 1, y);
        // протилежні боки у воді тайлсет не малює — беремо просто верх/низ
        if (n && s) return "T";
        if (w && e) return "L";
        if (n && w) return "TL"; if (n && e) return "TR";
        if (s && w) return "BL"; if (s && e) return "BR";
        if (n) return "T"; if (s) return "B"; if (w) return "L"; if (e) return "R";

        bool nw = !g(x - 1, y - 1), ne = !g(x + 1, y - 1),
             sw = !g(x - 1, y + 1), se = !g(x + 1, y + 1);
        if (se) return "IN_SE"; if (sw) return "IN_SW";
        if (ne) return "IN_NE"; if (nw) return "IN_NW";
        return "C";
    }

    /// Жовта вода біля піску, темна біля вулкана. Питаємо вісьмох сусідів,
    /// щоб колір не обривався рівно по береговій лінії.
    static string WaterSheet(Dictionary<int, GroundDef> lands,
                             System.Func<int, int, int> gv, int x, int y)
    {
        for (int j = -1; j <= 1; j++)
        for (int i = -1; i <= 1; i++)
            if (lands.TryGetValue(gv(x + i, y + j), out var k) && k.water != "water")
                return k.water;
        return "water";
    }

    // ── допоміжне ────────────────────────────────────────────────────────
    static Dictionary<int, T> Index<T>(T[] items, System.Func<T, int> key)
    {
        var d = new Dictionary<int, T>();
        foreach (var i in items) d[key(i)] = i;
        return d;
    }

    /// <summary>
    /// Шар мапи, що збирає тайли в пам'яті й кладе їх одним викликом.
    /// По одному SetTile на клітинку для села 200x200 — це 40 тисяч
    /// викликів, кожен зі своєю перебудовою сітки; збирання тривало б
    /// хвилини.
    /// </summary>
    class Batch
    {
        public readonly Tilemap map;
        readonly List<Vector3Int> pos = new List<Vector3Int>();
        readonly List<TileBase>   til = new List<TileBase>();

        public Batch(Tilemap m) { map = m; }
        public void SetTile(Vector3Int p, TileBase t) { pos.Add(p); til.Add(t); }
        public int Count => pos.Count;
        public void Flush()
        {
            if (pos.Count > 0) map.SetTiles(pos.ToArray(), til.ToArray());
            pos.Clear(); til.Clear();
        }
    }

    static Batch Layer(GameObject parent, string name, int order, Vector3 offset)
    {
        var go = new GameObject(name);
        go.transform.SetParent(parent.transform);
        go.transform.localPosition = offset;
        var tm = go.AddComponent<Tilemap>();
        go.AddComponent<TilemapRenderer>().sortingOrder = order;
        return new Batch(tm);
    }

    static Dictionary<string, Sprite> LoadSprites()
    {
        var map = new Dictionary<string, Sprite>();
        foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { Root + "/Art" }))
        foreach (var a in AssetDatabase.LoadAllAssetsAtPath(AssetDatabase.GUIDToAssetPath(guid)))
            if (a is Sprite s) map[s.name] = s;
        return map;
    }

    /// Тайли Unity — окремі ассети, тож робимо їх раз і кладемо в теку.
    static TileBase GetTile(string name)
    {
        if (_tiles.TryGetValue(name, out var cached)) return cached;

        if (!AssetDatabase.IsValidFolder(Root + "/Tiles"))
            AssetDatabase.CreateFolder(Root, "Tiles");

        string path = $"{Root}/Tiles/{name}.asset";
        var tile = AssetDatabase.LoadAssetAtPath<Tile>(path);
        if (tile == null)
        {
            if (!_sprites.TryGetValue(name, out var sp)) { _tiles[name] = null; return null; }
            tile = ScriptableObject.CreateInstance<Tile>();
            tile.sprite = sp;
            AssetDatabase.CreateAsset(tile, path);
        }
        _tiles[name] = tile;
        return tile;
    }
}
