using UnityEngine;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

/// <summary>
/// Герой і човен. Один компонент на двох, бо в грі це один мандрівник:
/// або йдеш пішки, або пливеш, і Е пересаджує.
///
/// Усі числа перенесені з гри як є:
///   пішки   46 px/с, бігом 72;
///   човен   розгін 170 (бігом 260), стеля 60 (90), тертя води 2.6,
///           удар об берег гасить швидкість до -0.3;
///   рух окремо по X і по Y — тому вздовж перешкоди ковзаєш, а не стаєш.
///
/// Рахуємо в ІГРОВИХ пікселях з віссю Y донизу, а на позицію Unity
/// переводимо в кінці кадру. Так перенесений код лишається дослівним, і
/// його можна звірити з оригіналом рядок у рядок.
/// </summary>
public class Traveller : MonoBehaviour
{
    public enum Mode { Foot, Boat }

    [Header("Мапа")]
    public MapData map;

    [Header("Спрайти")]
    public SpriteRenderer bodyRenderer;    // герой
    public SpriteRenderer boatRenderer;    // човен
    public Sprite[] charFrames;            // 12 рядків по 4 кадри
    public Sprite[] boatFrames;            // up, right, down, left

    [Header("Стан")]
    public Mode mode = Mode.Foot;
    public float px, py;                   // герой, ігрові пікселі
    public float bx, by;                   // човен

    // ряди аркуша: 0 право, 1 ліво, 2 вниз, 3 вгору
    static readonly int[] IdleRow = { 0, 1, 2, 3 };
    static readonly int[] WalkRow = { 4, 5, 6, 7 };
    const int RIGHT = 0, LEFT = 1, DOWN = 2, UP = 3;

    int   dir = DOWN;
    bool  moving;
    float animT;

    float vx, vy;          // швидкість човна
    int   boatDir = UP;
    float bobT;

    // межа, з якої можна стрибнути назад у човен
    const float BoardDistance = 50f;

    void Update()
    {
        float dt = Time.deltaTime;
        ReadInput(out float ix, out float iy, out bool run, out bool board);

        if (board) ToggleBoard();

        if (mode == Mode.Foot) StepFoot(dt, ix, iy, run);
        else                   StepBoat(dt, ix, iy, run);

        bobT += dt;
        Draw();
    }

    // ── пішки ────────────────────────────────────────────────────────────
    void StepFoot(float dt, float ix, float iy, bool run)
    {
        float spd = run ? 72f : 46f;
        moving = ix != 0f || iy != 0f;

        if (moving)
        {
            dir = Mathf.Abs(ix) >= Mathf.Abs(iy)
                ? (ix < 0 ? LEFT : RIGHT)
                : (iy < 0 ? UP : DOWN);

            float len = Mathf.Sqrt(ix * ix + iy * iy);
            ix /= len; iy /= len;

            // окремо по осях: інакше в стіну впираєшся намертво
            float nx = px + ix * spd * dt, ny = py + iy * spd * dt;
            if (map == null || !map.FootBlocked(nx, py)) px = nx;
            if (map == null || !map.FootBlocked(px, ny)) py = ny;
            animT += dt;
        }
        else animT = 0f;
    }

    // ── човен ────────────────────────────────────────────────────────────
    void StepBoat(float dt, float ix, float iy, bool run)
    {
        float acc  = run ? 260f : 170f;
        float maxv = run ? 90f  : 60f;
        const float friction = 2.6f;

        if (ix != 0f || iy != 0f)
        {
            float len = Mathf.Sqrt(ix * ix + iy * iy);
            ix /= len; iy /= len;
            vx += ix * acc * dt;
            vy += iy * acc * dt;
            boatDir = Mathf.Abs(ix) >= Mathf.Abs(iy)
                ? (ix < 0 ? LEFT : RIGHT)
                : (iy < 0 ? UP : DOWN);
        }

        vx -= vx * friction * dt;
        vy -= vy * friction * dt;

        float sp = Mathf.Sqrt(vx * vx + vy * vy);
        if (sp > maxv) { vx = vx / sp * maxv; vy = vy / sp * maxv; }

        bool vertical = boatDir == UP || boatDir == DOWN;
        float nx = bx + vx * dt, ny = by + vy * dt;
        if (map == null || !map.BoatBlocked(nx, by, vertical)) bx = nx; else vx *= -0.3f;
        if (map == null || !map.BoatBlocked(bx, ny, vertical)) by = ny; else vy *= -0.3f;
    }

    // ── пересадка ────────────────────────────────────────────────────────
    void ToggleBoard()
    {
        if (mode == Mode.Boat)
        {
            // шукаємо найближчу клітинку берега, на якій можна стояти
            Vector2? best = null;
            float bd = float.MaxValue;
            int ctx = Mathf.FloorToInt(bx / MapData.TILE);
            int cty = Mathf.FloorToInt(by / MapData.TILE);
            for (int j = -4; j <= 4; j++)
            for (int i = -4; i <= 4; i++)
            {
                float cx = (ctx + i + 0.5f) * MapData.TILE;
                float cy = (cty + j + 1f)   * MapData.TILE - 1f;
                if (map != null && map.FootBlocked(cx, cy)) continue;
                float d = Vector2.Distance(new Vector2(cx, cy), new Vector2(bx, by));
                if (d < bd) { bd = d; best = new Vector2(cx, cy); }
            }
            if (best.HasValue && bd < MapData.TILE * 3.2f)
            {
                px = best.Value.x; py = best.Value.y;
                dir = DOWN; moving = false; animT = 0f;
                vx = vy = 0f;
                mode = Mode.Foot;
            }
        }
        else
        {
            float d = Vector2.Distance(new Vector2(px, py), new Vector2(bx, by));
            if (d <= BoardDistance) mode = Mode.Boat;
        }
    }

    // ── малювання ────────────────────────────────────────────────────────
    void Draw()
    {
        // Спершу сам вузол, і аж потім спрайти. Якщо навпаки, батько
        // потягне дітей за собою вдруге, і герой поїде вдвічі далі, ніж
        // треба, — помилка тиха, бо все начебто рухається.
        transform.position = mode == Mode.Boat
            ? MapData.ToWorld(bx, by)
            : MapData.ToWorld(px, py);

        // човен гойдається на хвилі
        float bob = Mathf.Sin(bobT * 2.5f) * 1.2f;
        if (boatRenderer != null)
        {
            boatRenderer.transform.position = MapData.ToWorld(bx, by - bob);
            if (boatFrames != null && boatFrames.Length == 4)
                boatRenderer.sprite = boatFrames[BoatFrameIndex()];
            boatRenderer.sortingOrder = SortAt(by);
        }

        if (bodyRenderer != null)
        {
            bool onBoat = mode == Mode.Boat;
            bodyRenderer.enabled = !onBoat;
            if (!onBoat)
            {
                bodyRenderer.transform.position = MapData.ToWorld(px, py);
                int row = moving ? WalkRow[dir] : IdleRow[dir];
                int frame = moving ? (Mathf.FloorToInt(animT * 7f) % 4) : 0;
                int idx = row * 4 + frame;
                if (charFrames != null && idx < charFrames.Length)
                    bodyRenderer.sprite = charFrames[idx];
                bodyRenderer.sortingOrder = SortAt(py);
            }
        }
    }

    /// Хто нижче на екрані, той спереду. Та сама шкала, що в MapBuilder.
    static int SortAt(float gameY) => Mathf.RoundToInt(gameY);

    /// У грі кадри човна йдуть up, right, down, left.
    int BoatFrameIndex()
    {
        switch (boatDir)
        {
            case UP:    return 0;
            case RIGHT: return 1;
            case DOWN:  return 2;
            default:    return 3;
        }
    }

    // ── ввід ─────────────────────────────────────────────────────────────
    // Проєкт може бути налаштований на нову систему вводу, на стару або на
    // обидві. Тому обидві гілки, інакше на чужому налаштуванні керування
    // просто мовчить і незрозуміло чому.
    void ReadInput(out float x, out float y, out bool run, out bool board)
    {
        x = 0f; y = 0f; run = false; board = false;
#if ENABLE_INPUT_SYSTEM
        var k = Keyboard.current;
        if (k != null)
        {
            if (k.aKey.isPressed || k.leftArrowKey.isPressed)  x -= 1f;
            if (k.dKey.isPressed || k.rightArrowKey.isPressed) x += 1f;
            if (k.wKey.isPressed || k.upArrowKey.isPressed)    y -= 1f;   // Y донизу
            if (k.sKey.isPressed || k.downArrowKey.isPressed)  y += 1f;
            run   = k.leftShiftKey.isPressed || k.rightShiftKey.isPressed;
            board = k.eKey.wasPressedThisFrame;
            return;
        }
#endif
#if ENABLE_LEGACY_INPUT_MANAGER
        if (Input.GetKey(KeyCode.A) || Input.GetKey(KeyCode.LeftArrow))  x -= 1f;
        if (Input.GetKey(KeyCode.D) || Input.GetKey(KeyCode.RightArrow)) x += 1f;
        if (Input.GetKey(KeyCode.W) || Input.GetKey(KeyCode.UpArrow))    y -= 1f;
        if (Input.GetKey(KeyCode.S) || Input.GetKey(KeyCode.DownArrow))  y += 1f;
        run   = Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift);
        board = Input.GetKeyDown(KeyCode.E);
#endif
    }
}
