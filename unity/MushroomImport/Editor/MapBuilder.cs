using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Tilemaps;

/// <summary>
/// Збирає сцену з мапи, збереженої редактором мап (Data/Maps/*.json).
///
/// Мапа — це три шари чисел і список речей:
///   ground[i]  0 = вода, 1 = суша
///   path[i]    0 = немає стежки, інакше номер матеріалу
///   objects    "x,y" -> ключ речі з таблиці OBJECTS
///
/// Два автотайли, і вони РІЗНІ — це головне, що тут варто розуміти.
///
/// Земля вибирається за сусідами самої клітинки: дивимось, з яких боків
/// вода, і беремо відповідний край чи кут. Звичайний 9-фрагментний набір.
///
/// Стежка — ні. У Pixel Lands перехід намальований через СЕРЕДИНУ тайла,
/// тож тайл описує не клітинку, а ВЕРШИНУ — точку, де сходяться чотири
/// клітинки. Тому маска збирається з чотирьох клітинок навколо вершини, а
/// весь шар зсунутий на пів клітинки. Без цього зсуву стежка виглядає
/// розваленою — саме цей баг довго жив у грі.
///
/// Осі. У грі Y росте ВНИЗ, в Unity — ВГОРУ. Тому клітинка гри (x, y)
/// лягає в клітинку Unity (x, -y-1): так її нижній край збігається з
/// нижнім краєм ігрової.
/// </summary>
public static class MapBuilder
{
    const string Root = "Assets/MushroomImport";
    const int    PPU  = 16;

    // ── розбір JSON ──────────────────────────────────────────────────────
    [System.Serializable] class MapObj { public int x, y, rot; public bool flip; public string key; }
    [System.Serializable] class MapFile
    {
        public int w, h;
        public int[] ground, path, wall, wallh;
        public MapObj[] objects;
    }

    // ── таблиця стежки: маска чотирьох клітинок -> який тайл ────────────
    // біти: NW=8, NE=4, SW=2, SE=1
    static readonly string[] PathByMask =
    {
        null,    "TL",    "TR",    "T",
        "BL",    "L",     "C",     "IN_NW",
        "BR",    "C",     "R",     "IN_NE",
        "B",     "IN_SW", "IN_SE", "C"
    };

    [MenuItem("Tools/Mushroom/2. Зібрати мапу…")]
    public static void Run()
    {
        string f = EditorUtility.OpenFilePanel("Мапа", Root + "/Data/Maps", "json");
        if (string.IsNullOrEmpty(f)) return;

        var map = JsonUtility.FromJson<MapFile>(File.ReadAllText(f));
        Build(map, Path.GetFileNameWithoutExtension(f));
    }

    static void Build(MapFile m, string mapName)
    {
        var sprites = LoadSprites();
        var tiles   = new Dictionary<string, TileBase>();

        var root = new GameObject("Map_" + mapName);
        Undo.RegisterCreatedObjectUndo(root, "Зібрати мапу");

        var gridGo = new GameObject("Grid");
        gridGo.transform.SetParent(root.transform);
        var grid = gridGo.AddComponent<Grid>();
        grid.cellSize = Vector3.one;                 // 16 px = 1 юніт

        var water  = NewLayer(gridGo, "0_Water",  0, Vector3.zero);
        var ground = NewLayer(gridGo, "1_Ground", 1, Vector3.zero);
        // стежка живе на вершинах, тому зсунута на пів клітинки вліво й угору
        var path   = NewLayer(gridGo, "2_Path",   2, new Vector3(-0.5f, 0.5f, 0f));

        bool Land(int x, int y) =>
            x >= 0 && y >= 0 && x < m.w && y < m.h && m.ground[y * m.w + x] != 0;
        bool Path(int x, int y) =>
            x >= 0 && y >= 0 && x < m.w && y < m.h && m.path != null &&
            m.path.Length == m.w * m.h && m.path[y * m.w + x] != 0;

        int nGround = 0, nWater = 0, nPath = 0;

        for (int y = 0; y < m.h; y++)
        for (int x = 0; x < m.w; x++)
        {
            var cell = new Vector3Int(x, -y - 1, 0);

            if (Land(x, y))
            {
                string k = GroundKey(Land, x, y);
                var t = Tile(tiles, sprites, "island_" + k);
                if (t != null) { ground.SetTile(cell, t); nGround++; }
            }
            else
            {
                // варіант тайла беремо з координат — так на воді не видно сітки
                int v = ((x * 7 + y * 13) & 3) * 4;
                var t = Tile(tiles, sprites, "water_" + v);
                if (t != null) { water.SetTile(cell, t); nWater++; }
            }
        }

        // стежка: обходимо ВЕРШИНИ, тому меж на одну більше з кожного боку
        for (int y = 0; y <= m.h; y++)
        for (int x = 0; x <= m.w; x++)
        {
            int mask = (Path(x - 1, y - 1) ? 8 : 0) | (Path(x, y - 1) ? 4 : 0)
                     | (Path(x - 1, y)     ? 2 : 0) | (Path(x, y)     ? 1 : 0);
            string k = PathByMask[mask];
            if (k == null) continue;
            var t = Tile(tiles, sprites, "vpath_" + k);
            if (t != null) { path.SetTile(new Vector3Int(x, -y, 0), t); nPath++; }
        }

        // ── речі ─────────────────────────────────────────────────────────
        var objRoot = new GameObject("Objects");
        objRoot.transform.SetParent(root.transform);

        int nObj = 0, missing = 0;
        if (m.objects != null)
        {
            foreach (var o in m.objects)
            {
                if (!sprites.TryGetValue(o.key, out var sp)) { missing++; continue; }

                var go = new GameObject(o.key);
                go.transform.SetParent(objRoot.transform);
                // річ стоїть основою на нижньому краї своєї клітинки
                go.transform.localPosition = new Vector3(o.x + 0.5f, -o.y - 1f, 0f);
                if (o.flip) go.transform.localScale = new Vector3(-1f, 1f, 1f);
                if (o.rot != 0) go.transform.localRotation = Quaternion.Euler(0, 0, -90f * o.rot);

                var sr = go.AddComponent<SpriteRenderer>();
                sr.sprite = sp;
                // хто нижче на екрані — той спереду
                sr.sortingOrder = (o.y + 1) * PPU;
                nObj++;
            }
        }

        Selection.activeGameObject = root;
        Debug.Log($"Мапа «{mapName}»: земля {nGround}, вода {nWater}, стежка {nPath}, " +
                  $"речей {nObj}" + (missing > 0 ? $", не знайшов спрайтів: {missing}" : "."));
    }

    // ── земля: 9 фрагментів за сусідами клітинки ────────────────────────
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

    // ── допоміжне ────────────────────────────────────────────────────────
    static Tilemap NewLayer(GameObject parent, string name, int order, Vector3 offset)
    {
        var go = new GameObject(name);
        go.transform.SetParent(parent.transform);
        go.transform.localPosition = offset;
        var tm = go.AddComponent<Tilemap>();
        var tr = go.AddComponent<TilemapRenderer>();
        tr.sortingOrder = order - 100;      // увесь ландшафт — за речами
        return tm;
    }

    static Dictionary<string, Sprite> LoadSprites()
    {
        var map = new Dictionary<string, Sprite>();
        foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { Root + "/Art" }))
        {
            string p = AssetDatabase.GUIDToAssetPath(guid);
            foreach (var a in AssetDatabase.LoadAllAssetsAtPath(p))
                if (a is Sprite s) map[s.name] = s;
        }
        return map;
    }

    /// Тайли Unity — окремі ассети, тож робимо їх раз і кладемо в теку.
    static TileBase Tile(Dictionary<string, TileBase> cache,
                         Dictionary<string, Sprite> sprites, string name)
    {
        if (cache.TryGetValue(name, out var t)) return t;

        string dir = Root + "/Tiles";
        if (!AssetDatabase.IsValidFolder(dir)) AssetDatabase.CreateFolder(Root, "Tiles");

        string path = $"{dir}/{name}.asset";
        var tile = AssetDatabase.LoadAssetAtPath<Tile>(path);
        if (tile == null)
        {
            if (!sprites.TryGetValue(name, out var sp))
            {
                Debug.LogWarning($"немає спрайта «{name}» — спершу зроби «1. Нарізати аркуші»");
                cache[name] = null;
                return null;
            }
            tile = ScriptableObject.CreateInstance<Tile>();
            tile.sprite = sp;
            AssetDatabase.CreateAsset(tile, path);
        }
        cache[name] = tile;
        return tile;
    }
}
