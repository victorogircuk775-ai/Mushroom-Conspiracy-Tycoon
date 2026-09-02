using UnityEditor;
using UnityEngine;

/// <summary>
/// Готує сцену під піксель-арт: камера, тло, режим сортування.
///
/// Найважливіше тут — Transparency Sort Mode. За замовчуванням Unity
/// сортує спрайти за відстанню до камери, а в грі згори вниз усе має
/// вирішувати Y: хто нижче на екрані, той спереду. Інакше герой ходитиме
/// крізь дерева то попереду, то позаду, залежно від дрібниць.
/// </summary>
public static class SceneSetup
{
    [MenuItem("Tools/Mushroom/3. Налаштувати камеру й сортування")]
    public static void Run()
    {
        var cam = Camera.main;
        if (cam == null)
        {
            Debug.LogError("У сцені немає камери з тегом MainCamera.");
            return;
        }

        cam.orthographic = true;
        // 16 клітинок у висоту. Гра має ZOOM 2.5 при вікні 1080 px, тобто
        // 1080 / (16 * 2.5) = 27 клітинок; тут беремо ближче, щоб у редакторі
        // було видно деталі — крути під себе.
        cam.orthographicSize   = 8f;
        cam.backgroundColor    = new Color32(0x3b, 0x6e, 0xe0, 0xff); // та сама вода
        cam.clearFlags         = CameraClearFlags.SolidColor;
        cam.transparencySortMode = TransparencySortMode.CustomAxis;
        cam.transparencySortAxis = new Vector3(0f, 1f, 0f);

        // те саме для всього проєкту, а не лише для цієї камери
        var gs = new SerializedObject(
            AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset")[0]);
        var mode = gs.FindProperty("m_TransparencySortMode");
        var axis = gs.FindProperty("m_TransparencySortAxis");
        if (mode != null && axis != null)
        {
            mode.intValue     = (int)TransparencySortMode.CustomAxis;
            axis.vector3Value = new Vector3(0f, 1f, 0f);
            gs.ApplyModifiedProperties();
        }

        Debug.Log("Камера готова. Тепер додай їй компонент Pixel Perfect Camera " +
                  "(Add Component -> Pixel Perfect Camera), постав Assets PPU = 16 " +
                  "і Reference Resolution 480 x 270.");
    }
}
