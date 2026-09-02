using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.U2D.Sprites;
using UnityEngine;

/// <summary>
/// Ріже аркуші на окремі спрайти за списком Data/sprites.json.
///
/// Автонарізка Unity по рівній сітці тут не годиться: у паках немає жодної
/// рівної сітки. Кожна річ має свій прямокутник — дерево 30x32, кущ 16x15,
/// айсберг 58x34 — і гра малює саме їх. Тому прямокутники беремо ті самі,
/// що й гра, з таблиці OBJECTS, витягнутої скриптом tools/unity_export.py.
///
/// Точка опори (pivot) у реквізиту — низ по центру: гра ставить річ основою
/// на клітинку, а не центром. У тайлів ландшафту — центр.
/// </summary>
public static class SheetSlicer
{
    const string DataPath = "Assets/MushroomImport/Data/sprites.json";
    const string ArtPath  = "Assets/MushroomImport/Art";

    [System.Serializable]
    class Entry
    {
        public string sheet;
        public string name;
        public string folder;      // Sheets, Npc або Mobs
        public int x, y, w, h;
        public float[] pivot;
    }

    [System.Serializable]
    class EntryList { public Entry[] items; }

    [MenuItem("Tools/Mushroom/1. Нарізати аркуші")]
    public static void Run()
    {
        var file = new FileInfo(DataPath);
        if (!file.Exists)
        {
            Debug.LogError($"Не знайшов {DataPath}. Тека MushroomImport має лежати в Assets.");
            return;
        }

        var all = JsonUtility.FromJson<EntryList>(File.ReadAllText(DataPath)).items;

        // Ключ — шлях, а не саме ім'я аркуша: селяни й моби лежать у своїх
        // теках, і там трапляються ті самі імена, що серед реквізиту.
        var bySheet = new Dictionary<string, List<Entry>>();
        foreach (var e in all)
        {
            string dir  = string.IsNullOrEmpty(e.folder) ? "Sheets" : e.folder;
            string path = $"{ArtPath}/{dir}/{e.sheet}.png";
            if (!bySheet.TryGetValue(path, out var list))
                bySheet[path] = list = new List<Entry>();
            list.Add(e);
        }

        var factories = new SpriteDataProviderFactories();
        factories.Init();

        int sprites = 0, sheets = 0;
        try
        {
            AssetDatabase.StartAssetEditing();
            foreach (var pair in bySheet)
            {
                string path = pair.Key;
                var ti = AssetImporter.GetAtPath(path) as TextureImporter;
                if (ti == null) { Debug.LogWarning($"немає аркуша: {path}"); continue; }

                ti.spriteImportMode = SpriteImportMode.Multiple;
                ti.SaveAndReimport();

                var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
                if (tex == null) { Debug.LogWarning($"не читається: {path}"); continue; }
                int th = tex.height;

                var provider = factories.GetSpriteEditorDataProviderFromObject(ti);
                provider.InitSpriteEditorDataProvider();

                var rects = new List<SpriteRect>();
                foreach (var e in pair.Value)
                {
                    var px = e.pivot != null && e.pivot.Length == 2
                           ? new Vector2(e.pivot[0], e.pivot[1])
                           : new Vector2(0.5f, 0f);
                    rects.Add(new SpriteRect
                    {
                        name      = e.name,
                        // У грі Y рахується від ВЕРХУ аркуша, в Unity — від НИЗУ.
                        rect      = new Rect(e.x, th - e.y - e.h, e.w, e.h),
                        pivot     = px,
                        alignment = SpriteAlignment.Custom,
                        spriteID  = GUID.Generate()
                    });
                }

                provider.SetSpriteRects(rects.ToArray());

                // Без цієї таблиці Unity губить зв'язок «ім'я -> спрайт»
                // за наступного імпорту, і всі посилання в сценах рвуться.
                var names = provider.GetDataProvider<ISpriteNameFileIdDataProvider>();
                if (names != null)
                {
                    var pairs = new List<SpriteNameFileIdPair>();
                    foreach (var r in rects) pairs.Add(new SpriteNameFileIdPair(r.name, r.spriteID));
                    names.SetNameFileIdPairs(pairs);
                }

                provider.Apply();
                ti.SaveAndReimport();

                sprites += rects.Count;
                sheets++;
            }
        }
        finally
        {
            AssetDatabase.StopAssetEditing();
            AssetDatabase.Refresh();
        }

        Debug.Log($"Нарізано {sprites} спрайтів у {sheets} аркушах.");
    }
}
