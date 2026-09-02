using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// Мапа під час гри: де суша, де вода і що заступає дорогу.
///
/// Зіткнення тут свої, а не фізика Unity, — так само, як у грі. Причина
/// не в упертості: рух у грі перевіряє чотири точки під ногами по СІТЦІ,
/// а не колайдером, і саме тому герой не може стати краєм над водою.
/// Rigidbody2D дав би інакшу поведінку, і довелося б підганяти її на око
/// замість того, щоб перенести готові числа.
///
/// Речі заступають дорогу двома способами, і обидва з гри:
///   * коробка solid — прямокутник біля основи (дерева, каміння, бочки);
///   * маска — сам малюнок речі. Будинок неправильної форми коробкою не
///     опишеш: або пускало б крізь ґанок, або впиралося б у порожнє небо
///     над дахом. Тому для будівель гра бере альфа-канал спрайта й
///     питає його попіксельно. Маску тут запікає MapBuilder під час
///     збирання мапи, розпакувавши PNG.
///
/// Координати ІГРОВІ: пікселі, вісь Y донизу. Traveller рахує рух у них,
/// а на позицію Unity переводить наприкінці кадру — так перенесений код
/// лишається дослівним і його можна звірити з оригіналом.
/// </summary>
public class MapData : MonoBehaviour
{
    public const int TILE = 16;
    public const int P_HW = 4, P_H = 5, P_SQZ = 3;

    public int width, height;
    public int[] ground;                    // 0 вода, 1..5 типи суші

    /// Прямокутник біля основи речі.
    [System.Serializable]
    public struct SolidBox
    {
        public float cx, by;                // центр по X, низ по Y
        public float sw, sh;                // ширина й висота, як solid у грі
    }

    /// Форма будівлі, знята з альфа-каналу. Біти пакуємо по вісім у байт:
    /// хата 111x96 — це 10 656 пікселів, тобто 1.3 КБ замість 10 КБ.
    [System.Serializable]
    public struct MaskDef
    {
        public int w, h;
        public byte[] bits;
    }

    /// Де саме стоїть така форма.
    [System.Serializable]
    public struct MaskUse
    {
        public int def;
        public float cx, by;
    }

    public List<SolidBox> solids = new List<SolidBox>();
    public MaskDef[] maskDefs = new MaskDef[0];
    public List<MaskUse> maskUses = new List<MaskUse>();

    public bool IsLand(int tx, int ty)
    {
        if (ground == null || tx < 0 || ty < 0 || tx >= width || ty >= height) return false;
        return ground[ty * width + tx] != 0;
    }

    // ── коробка під ногами: не можна стояти краєм над водою ─────────────
    static readonly int[,] Feet = { { -P_HW, 0 }, { P_HW, 0 }, { -P_HW, -P_H }, { P_HW, -P_H } };

    public bool FootBlocked(float px, float py)
    {
        for (int i = 0; i < 4; i++)
        {
            int tx = Mathf.FloorToInt((px + Feet[i, 0]) / (float)TILE);
            int ty = Mathf.FloorToInt((py + Feet[i, 1]) / (float)TILE);
            if (!IsLand(tx, ty)) return true;
        }
        return ObjectBlocked(px, py);
    }

    public bool ObjectBlocked(float px, float py)
    {
        for (int i = 0; i < solids.Count; i++)
        {
            var s = solids[i];
            if (Mathf.Abs(px - s.cx) < s.sw / 2f + P_SQZ &&
                s.by - py < s.sh && py - s.by < P_H) return true;
        }

        for (int i = 0; i < maskUses.Count; i++)
        {
            var u = maskUses[i];
            if (u.def < 0 || u.def >= maskDefs.Length) continue;
            var d = maskDefs[u.def];
            if (d.bits == null || d.w <= 0) continue;

            if (Mathf.Abs(px - u.cx) > d.w / 2f + P_SQZ + 2) continue;
            if (py < u.by - d.h - P_H - 2 || py > u.by + P_H + 2) continue;

            // Питаємо кілька точок під ногами, а не одну: інакше в вузьку
            // щілину між будинками можна було б протиснутися боком.
            for (int dx = -P_SQZ; dx <= P_SQZ; dx += 2)
            for (int dy = 0; dy >= -P_H; dy--)
            {
                int lx = Mathf.FloorToInt(px + dx - (u.cx - d.w / 2f));
                int ly = Mathf.FloorToInt(py + dy - (u.by - d.h));
                if (lx < 0 || ly < 0 || lx >= d.w || ly >= d.h) continue;
                int bit = ly * d.w + lx;
                if ((d.bits[bit >> 3] & (1 << (bit & 7))) != 0) return true;
            }
        }
        return false;
    }

    /// Човен, навпаки, стоїть на воді й упирається в сушу. Коробка в нього
    /// довга вздовж курсу: 17 на 8 пікселів, і повертається разом з носом.
    public bool BoatBlocked(float px, float py, bool vertical)
    {
        int hx = vertical ? 8 : 17;
        int hy = vertical ? 17 : 8;
        for (int ox = -hx; ox <= hx; ox += hx)
        for (int oy = -hy; oy <= hy; oy += hy)
        {
            if (ox == 0 && oy == 0) continue;
            if (IsLand(Mathf.FloorToInt((px + ox) / (float)TILE),
                       Mathf.FloorToInt((py + oy) / (float)TILE))) return true;
        }
        return false;
    }

    /// Ігрові пікселі -> світ Unity. У грі Y донизу, тут догори.
    public static Vector3 ToWorld(float px, float py)
    {
        return new Vector3(px / TILE, -py / TILE, 0f);
    }
}
