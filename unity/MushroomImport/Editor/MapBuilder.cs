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
    [System.Serializable] class ObjDef  { public string key, sheet, name; public int w, h;
                                      public int[] solid; public bool mask, noHit;
                                      public int[] vert; public int vrep; }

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
        string f = EditorUtility.OpenFilePanel("Мапа з редактора мап", Root + "/Data/Maps", "json");
        if (string.IsNullOrEmpty(f)) return;

        var map = ReadMap(File.ReadAllText(f));
        if (map == null || map.w <= 0 || map.h <= 0)
        {
            Debug.LogError($"Не зрозумів файл {Path.GetFileName(f)}. " +
                           "Це має бути мапа, збережена редактором мап.");
            return;
        }
        Build(map, Path.GetFileNameWithoutExtension(f));
    }

    /// <summary>
    /// Читає мапу так, як її зберігає редактор мап, — щоб файл можна було
    /// взяти прямо із Завантажень, нічим не переганяючи.
    ///
    /// Речі в редакторі лежать словником: ключ «x,y», значення — назва
    /// речі або {id, rot, flip}, якщо її повернули чи віддзеркалили.
    /// JsonUtility словників не вміє, тому розбираємо самі (MiniJson).
    /// Заразом розуміємо й масив — у такому вигляді речі лежать у мапах,
    /// які зробив експорт із гри.
    /// </summary>
    static MapFile ReadMap(string json)
    {
        var d = MiniJson.AsObject(MiniJson.Parse(json));
        if (d == null) return null;

        var m = new MapFile();
        m.w = MiniJson.AsInt(Get(d, "w"));
        m.h = MiniJson.AsInt(Get(d, "h"));
        m.ground = MiniJson.AsIntArray(Get(d, "ground"));
        m.path   = MiniJson.AsIntArray(Get(d, "path"));
        m.wall   = MiniJson.AsIntArray(Get(d, "wall"));
        m.wallh  = MiniJson.AsIntArray(Get(d, "wallh"));

        var objs = new List<MapObj>();
        object raw = Get(d, "objects");

        var asDict = MiniJson.AsObject(raw);
        if (asDict != null)
        {
            foreach (var kv in asDict)
            {
                int comma = kv.Key.IndexOf(',');
                if (comma <= 0) continue;
                if (!int.TryParse(kv.Key.Substring(0, comma), out int ox)) continue;
                if (!int.TryParse(kv.Key.Substring(comma + 1), out int oy)) continue;
                objs.Add(ReadObj(kv.Value, ox, oy));
            }
        }
        else
        {
            var asList = MiniJson.AsList(raw);
            if (asList != null)
                foreach (var item in asList)
                {
                    var o = MiniJson.AsObject(item);
                    if (o == null) continue;
                    var mo = ReadObj(Get(o, "key") ?? Get(o, "id"),
                                     MiniJson.AsInt(Get(o, "x")), MiniJson.AsInt(Get(o, "y")));
                    mo.rot  = MiniJson.AsInt(Get(o, "rot"),  mo.rot);
                    mo.flip = MiniJson.AsBool(Get(o, "flip"), mo.flip);
                    objs.Add(mo);
                }
        }

        m.objects = objs.ToArray();
        return m;
    }

    static object Get(Dictionary<string, object> d, string key) =>
        d != null && d.TryGetValue(key, out var v) ? v : null;

    /// Значення речі — або просто назва, або {id, rot, flip}.
    static MapObj ReadObj(object value, int x, int y)
    {
        var mo = new MapObj { x = x, y = y };
        var o = MiniJson.AsObject(value);
        if (o != null)
        {
            mo.key  = MiniJson.AsString(Get(o, "id")) ?? MiniJson.AsString(Get(o, "key"));
            mo.rot  = MiniJson.AsInt(Get(o, "rot"));
            mo.flip = MiniJson.AsBool(Get(o, "flip"));
        }
        else mo.key = MiniJson.AsString(value);
        return mo;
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

                // Бічний вигляд. Паркан, повернутий як картинка, стає
                // ЛЕЖАЧИМ парканом, а не парканом, що йде вглиб. Тому для
                // повороту на 90° у паку є окремий спрайт, і його треба
                // взяти, а не крутити горизонтальний. Прогін короткий —
                // 16 px, тобто одна клітинка, — тож повторюємо його vrep
                // разів, щоб укрити ті самі дві клітинки, що й лежачий.
                bool side = (o.rot == 90 || o.rot == 270)
                            && def != null && def.vert != null && def.vert.Length == 4
                            && _sprites.TryGetValue(o.key + "__v", out var vsp);
                if (side)
                {
                    _sprites.TryGetValue(o.key + "__v", out sp);
                    int rep = Mathf.Max(1, def.vrep);
                    float step = def.vert[3] / (float)TILE;
                    for (int k = 0; k < rep; k++)
                    {
                        var vgo = new GameObject(o.key);
                        vgo.transform.SetParent(objRoot.transform);
                        vgo.transform.localPosition = new Vector3(
                            o.x + 0.5f, -o.y - 1f - inset / TILE + k * step, 0f);
                        var vsr = vgo.AddComponent<SpriteRenderer>();
                        vsr.sprite = sp;
                        vsr.sortingOrder = (o.y + 1) * PPU;
                    }
                    nObj++;
                    continue;
                }

                var go = new GameObject(o.key);
                go.transform.SetParent(objRoot.transform);

                var pos = new Vector3(o.x + 0.5f, -o.y - 1f - inset / TILE, 0f);

                if (o.rot != 0)
                {
                    // rot у редакторі — це ГРАДУСИ (90, 180, 270), не чверті
                    // оберту. На екрані поворот за годинниковою, у Unity вісь
                    // Z навпаки, звідси мінус.
                    var q = Quaternion.Euler(0f, 0f, -o.rot);
                    go.transform.localRotation = q;

                    // Редактор крутить річ навколо ЦЕНТРУ, а точка опори
                    // спрайта в нас унизу. Якщо просто повернути, річ
                    // поїде вбік на пів своєї висоти — повернуті паркани
                    // опинилися б на сусідній клітинці. Тому зсуваємо так,
                    // щоб центр лишився там, де його малює редактор.
                    float half = (def != null ? def.h : TILE) / (2f * TILE);
                    var centre = pos + new Vector3(0f, half, 0f);
                    pos = centre - q * new Vector3(0f, half, 0f);
                }

                // Дзеркалення в редакторі теж навколо центру, але по X точка
                // опори вже посередині — тут зсув не потрібен.
                if (o.flip) go.transform.localScale = new Vector3(-1f, 1f, 1f);

                go.transform.localPosition = pos;

                var sr = go.AddComponent<SpriteRenderer>();
                sr.sprite = sp;
                sr.sortingOrder = (o.y + 1) * PPU;   // хто нижче, той спереду
                nObj++;
            }
        }

        water.Flush(); ground.Flush(); floor.Flush(); wallFace.Flush();
        foreach (var l in pathLayer.Values) l.Flush();
        foreach (var l in wallLayer.Values) l.Flush();

        // ── те, з чим герой стикається ───────────────────────────────────
        var data = root.AddComponent<MapData>();
        data.width  = m.w;
        data.height = m.h;
        data.ground = m.ground;
        BakeCollision(m, objDef, data);

        var spawn = SpawnPoint(c, m);
        bool hasBoat = BoatPoint(c, data, m, spawn, out var boat);
        SpawnTraveller(root, data, spawn, boat, hasBoat);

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


    // ── зіткнення ────────────────────────────────────────────────────────
    /// <summary>
    /// Запікає в мапу те, з чим герой стикається.
    ///
    /// Дві різні речі, і обидві з гри. Дерево чи бочку описує коробка
    /// solid біля основи. Будинок коробкою не опишеш — або пускало б крізь
    /// ґанок, або впиралося б у порожнє небо над дахом; тому для будівель
    /// беремо сам малюнок і питаємо його альфа-канал попіксельно.
    ///
    /// PNG читаємо з диска й розпаковуємо у тимчасову текстуру, а не
    /// вмикаємо Read/Write на ассеті: інакше кожна картинка гри назавжди
    /// займала б удвічі більше пам'яті заради разової операції.
    /// </summary>
    static void BakeCollision(MapFile m, Dictionary<string, ObjDef> objDef, MapData data)
    {
        var defs   = new List<MapData.MaskDef>();
        var byKey  = new Dictionary<string, int>();

        if (m.objects == null) return;
        foreach (var o in m.objects)
        {
            if (string.IsNullOrEmpty(o.key)) continue;
            if (!objDef.TryGetValue(o.key, out var def) || def.noHit) continue;

            float cx = (o.x + 0.5f) * TILE;      // центр по X
            float by = (o.y + 1f)   * TILE;      // низ, там де річ стоїть

            if (def.mask)
            {
                if (!byKey.TryGetValue(o.key, out int idx))
                {
                    idx = MakeMask(o.key, def, defs);
                    byKey[o.key] = idx;
                }
                if (idx >= 0)
                {
                    data.maskUses.Add(new MapData.MaskUse { def = idx, cx = cx, by = by });
                    continue;
                }
            }

            if (def.solid != null && def.solid.Length == 2)
                data.solids.Add(new MapData.SolidBox
                { cx = cx, by = by, sw = def.solid[0], sh = def.solid[1] });
        }
        data.maskDefs = defs.ToArray();
    }

    static int MakeMask(string key, ObjDef def, List<MapData.MaskDef> defs)
    {
        if (!_sprites.TryGetValue(key, out var sp)) return -1;

        string path = AssetDatabase.GetAssetPath(sp);
        if (string.IsNullOrEmpty(path)) return -1;

        var tex = new Texture2D(2, 2, TextureFormat.RGBA32, false);
        if (!tex.LoadImage(File.ReadAllBytes(path))) { Object.DestroyImmediate(tex); return -1; }

        var r = sp.textureRect;
        int w = Mathf.RoundToInt(r.width), h = Mathf.RoundToInt(r.height);
        int x0 = Mathf.RoundToInt(r.x),    y0 = Mathf.RoundToInt(r.y);

        var bits = new byte[(w * h + 7) / 8];
        var px = tex.GetPixels(x0, y0, w, h);
        for (int j = 0; j < h; j++)
        for (int i = 0; i < w; i++)
        {
            // у текстурі рядки знизу вгору, у масці — згори вниз, як у грі
            if (px[(h - 1 - j) * w + i].a <= 0.5f) continue;
            int bit = j * w + i;
            bits[bit >> 3] |= (byte)(1 << (bit & 7));
        }
        Object.DestroyImmediate(tex);

        defs.Add(new MapData.MaskDef { w = w, h = h, bits = bits });
        return defs.Count - 1;
    }

    // ── де почати ────────────────────────────────────────────────────────
    /// Найближча до середини клітинка, на якій можна стояти.
    static Vector2 SpawnPoint(Cells c, MapFile m)
    {
        int cx = m.w / 2, cy = m.h / 2;
        for (int r = 0; r < Mathf.Max(m.w, m.h); r++)
        for (int j = -r; j <= r; j++)
        for (int i = -r; i <= r; i++)
        {
            if (Mathf.Abs(i) != r && Mathf.Abs(j) != r) continue;   // тільки обід
            int x = cx + i, y = cy + j;
            if (c.IsLand(x, y) && c.IsLand(x - 1, y) && c.IsLand(x + 1, y) &&
                c.IsLand(x, y - 1) && c.IsLand(x, y + 1))
                return new Vector2((x + 0.5f) * TILE, (y + 1f) * TILE - 1f);
        }
        return new Vector2(cx * TILE, cy * TILE);
    }

    /// <summary>
    /// Де поставити човен.
    ///
    /// Просто «найближча вода» не годиться: човен довгий — 17 пікселів
    /// уздовж курсу, — і біля самого берега його коробка одразу впирається
    /// в сушу. Тоді він стоїть намертво і здається зламаним. Тому шукаємо
    /// воду, де він справді поміститься, причому в обох поворотах: інакше
    /// відпливти можна було б лише в один бік.
    ///
    /// Якщо відкритої води на мапі немає (данжеон), човна не буде зовсім.
    /// </summary>
    static bool BoatPoint(Cells c, MapData data, MapFile m, Vector2 spawn, out Vector2 spot)
    {
        int sx = Mathf.FloorToInt(spawn.x / TILE), sy = Mathf.FloorToInt(spawn.y / TILE);
        for (int r = 1; r < Mathf.Max(m.w, m.h); r++)
        for (int j = -r; j <= r; j++)
        for (int i = -r; i <= r; i++)
        {
            if (Mathf.Abs(i) != r && Mathf.Abs(j) != r) continue;
            int x = sx + i, y = sy + j;
            if (x < 0 || y < 0 || x >= m.w || y >= m.h) continue;
            if (c.IsLand(x, y)) continue;

            float px = (x + 0.5f) * TILE, py = (y + 0.5f) * TILE;
            if (data.BoatBlocked(px, py, true) || data.BoatBlocked(px, py, false)) continue;
            spot = new Vector2(px, py);
            return true;
        }
        spot = spawn;
        return false;
    }

    static void SpawnTraveller(GameObject root, MapData data, Vector2 spawn,
                               Vector2 boat, bool hasBoat)
    {
        var go = new GameObject("Traveller");
        go.transform.SetParent(root.transform);

        var body = new GameObject("Body").AddComponent<SpriteRenderer>();
        body.transform.SetParent(go.transform);
        SpriteRenderer boatGo = null;
        if (hasBoat)
        {
            boatGo = new GameObject("Boat").AddComponent<SpriteRenderer>();
            boatGo.transform.SetParent(go.transform);
        }

        var t = go.AddComponent<Traveller>();
        t.map = data;
        t.bodyRenderer = body;
        t.boatRenderer = boatGo;
        t.px = spawn.x; t.py = spawn.y;
        t.bx = boat.x;  t.by = boat.y;

        // 12 рядів по 4 кадри: 0..3 спокій, 4..7 хода, 8..11 удар
        t.charFrames = new Sprite[48];
        for (int row = 0; row < 12; row++)
        for (int col = 0; col < 4; col++)
            _sprites.TryGetValue($"hana_{row}_{col}", out t.charFrames[row * 4 + col]);

        if (hasBoat)
        {
            t.boatFrames = new Sprite[4];
            for (int i = 0; i < 4; i++) _sprites.TryGetValue($"boat_{i}", out t.boatFrames[i]);
        }

        var cam = Camera.main;
        if (cam != null)
        {
            var f = cam.GetComponent<PixelFollowCamera>() ?? cam.gameObject.AddComponent<PixelFollowCamera>();
            f.target = go.transform;
            f.pixelsPerUnit = PPU;
            var p = MapData.ToWorld(spawn.x, spawn.y);
            cam.transform.position = new Vector3(p.x, p.y, cam.transform.position.z);
        }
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
