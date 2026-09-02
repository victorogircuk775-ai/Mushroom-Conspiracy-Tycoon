using UnityEditor;
using UnityEngine;

/// <summary>
/// Налаштування імпорту для всього піксель-арту гри.
///
/// Unity за замовчуванням згладжує текстури й стискає їх у DXT. Для гри,
/// намальованої по пікселю, це смерть: спрайти стають милом, а на межах
/// сусідніх тайлів вилазять шви від стиснення. Виставляти це руками на
/// 203 файлах — марна робота, тому воно робиться тут, автоматично, під
/// час імпорту.
///
/// Один тайл гри — 16 px, тож Pixels Per Unit теж 16: одна клітинка
/// дорівнює одному юніту Unity, і всі координати з мап лягають один в
/// один, без перерахунків.
/// </summary>
public class PixelArtImporter : AssetPostprocessor
{
    public const int PPU = 16;
    const string Root = "Assets/MushroomImport/Art";

    void OnPreprocessTexture()
    {
        if (!assetPath.Replace('\\', '/').StartsWith(Root)) return;

        var ti = (TextureImporter)assetImporter;
        ti.textureType         = TextureImporterType.Sprite;
        ti.spritePixelsPerUnit = PPU;
        ti.filterMode          = FilterMode.Point;   // без згладжування
        ti.mipmapEnabled       = false;
        ti.alphaIsTransparency = true;
        ti.wrapMode            = TextureWrapMode.Clamp;
        ti.npotScale           = TextureImporterNPOTScale.None;

        // Читаємо наявні налаштування й дописуємо своє. Саме читаємо, а не
        // створюємо порожні: інакше затерли б spriteMode, і вся нарізка
        // аркушів злітала б за кожного перезаходу в проєкт.
        var s = new TextureImporterSettings();
        ti.ReadTextureSettings(s);
        s.spriteMeshType = SpriteMeshType.FullRect;  // прямокутник, не обтяжка
        s.spriteExtrude  = 0;                        // без полів навколо кадру
        ti.SetTextureSettings(s);

        var p = ti.GetDefaultPlatformTextureSettings();
        p.textureCompression = TextureImporterCompression.Uncompressed;
        p.maxTextureSize     = 8192;
        ti.SetPlatformTextureSettings(p);
    }
}
