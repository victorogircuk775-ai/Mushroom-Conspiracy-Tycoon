using System.Collections.Generic;
using System.Globalization;
using System.Text;

/// <summary>
/// Маленький читач JSON.
///
/// Потрібен, бо вбудований JsonUtility не вміє словників, а редактор мап
/// зберігає речі саме словником: ключ «x,y», значення — назва речі. Гнути
/// формат редактора під Unity було б неправильно: тоді кожну збережену
/// мапу довелося б спершу переганяти через окремий скрипт, і людина, яка
/// щойно намалювала мапу, не змогла б просто відкрити її тут.
///
/// Розбирає рівно те, що є в мапах: об'єкти, масиви, рядки, числа,
/// true/false/null. Без коментарів і без \u-екранувань понад потрібне.
/// </summary>
public static class MiniJson
{
    public static object Parse(string json)
    {
        int i = 0;
        var v = ReadValue(json, ref i);
        return v;
    }

    // ── зручні перетворення ──────────────────────────────────────────────
    public static Dictionary<string, object> AsObject(object o) => o as Dictionary<string, object>;
    public static List<object> AsList(object o) => o as List<object>;

    public static int AsInt(object o, int fallback = 0) =>
        o is double d ? (int)d : (o is bool b ? (b ? 1 : 0) : fallback);

    public static bool AsBool(object o, bool fallback = false) =>
        o is bool b ? b : (o is double d ? d != 0 : fallback);

    public static string AsString(object o) => o as string;

    /// Масив чисел -> int[]. Саме так лежать шари мапи.
    public static int[] AsIntArray(object o)
    {
        var l = o as List<object>;
        if (l == null) return null;
        var a = new int[l.Count];
        for (int i = 0; i < l.Count; i++) a[i] = AsInt(l[i]);
        return a;
    }

    // ── власне розбір ────────────────────────────────────────────────────
    static void SkipWhite(string s, ref int i)
    {
        while (i < s.Length && (s[i] == ' ' || s[i] == '\t' || s[i] == '\n' || s[i] == '\r')) i++;
    }

    static object ReadValue(string s, ref int i)
    {
        SkipWhite(s, ref i);
        if (i >= s.Length) return null;

        char c = s[i];
        if (c == '{') return ReadObject(s, ref i);
        if (c == '[') return ReadArray(s, ref i);
        if (c == '"') return ReadString(s, ref i);

        if (s.Length - i >= 4 && string.CompareOrdinal(s, i, "true", 0, 4) == 0)
        { i += 4; return true; }
        if (s.Length - i >= 5 && string.CompareOrdinal(s, i, "false", 0, 5) == 0)
        { i += 5; return false; }
        if (s.Length - i >= 4 && string.CompareOrdinal(s, i, "null", 0, 4) == 0)
        { i += 4; return null; }

        return ReadNumber(s, ref i);
    }

    static Dictionary<string, object> ReadObject(string s, ref int i)
    {
        var d = new Dictionary<string, object>();
        i++;                                    // {
        SkipWhite(s, ref i);
        if (i < s.Length && s[i] == '}') { i++; return d; }

        while (i < s.Length)
        {
            SkipWhite(s, ref i);
            string key = ReadString(s, ref i);
            SkipWhite(s, ref i);
            if (i < s.Length && s[i] == ':') i++;
            d[key] = ReadValue(s, ref i);
            SkipWhite(s, ref i);
            if (i < s.Length && s[i] == ',') { i++; continue; }
            if (i < s.Length && s[i] == '}') { i++; break; }
            break;
        }
        return d;
    }

    static List<object> ReadArray(string s, ref int i)
    {
        var l = new List<object>();
        i++;                                    // [
        SkipWhite(s, ref i);
        if (i < s.Length && s[i] == ']') { i++; return l; }

        while (i < s.Length)
        {
            l.Add(ReadValue(s, ref i));
            SkipWhite(s, ref i);
            if (i < s.Length && s[i] == ',') { i++; continue; }
            if (i < s.Length && s[i] == ']') { i++; break; }
            break;
        }
        return l;
    }

    static string ReadString(string s, ref int i)
    {
        if (i >= s.Length || s[i] != '"') return "";
        i++;                                    // "
        var sb = new StringBuilder();
        while (i < s.Length && s[i] != '"')
        {
            if (s[i] == '\\' && i + 1 < s.Length)
            {
                i++;
                switch (s[i])
                {
                    case 'n': sb.Append('\n'); break;
                    case 't': sb.Append('\t'); break;
                    case 'r': sb.Append('\r'); break;
                    case 'b': sb.Append('\b'); break;
                    case 'f': sb.Append('\f'); break;
                    case 'u':
                        if (i + 4 < s.Length)
                        {
                            sb.Append((char)int.Parse(s.Substring(i + 1, 4),
                                      NumberStyles.HexNumber, CultureInfo.InvariantCulture));
                            i += 4;
                        }
                        break;
                    default: sb.Append(s[i]); break;
                }
            }
            else sb.Append(s[i]);
            i++;
        }
        i++;                                    // "
        return sb.ToString();
    }

    static object ReadNumber(string s, ref int i)
    {
        int start = i;
        while (i < s.Length && (char.IsDigit(s[i]) || s[i] == '-' || s[i] == '+' ||
                                s[i] == '.' || s[i] == 'e' || s[i] == 'E')) i++;
        double.TryParse(s.Substring(start, i - start), NumberStyles.Float,
                        CultureInfo.InvariantCulture, out double v);
        return v;
    }
}
