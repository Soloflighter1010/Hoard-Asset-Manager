// How the Hoard windows look: the app's own colours (dark, or light with Unity's light skin), its logo, and the
// pieces the app is made of (rounded buttons, pills, store tabs, tiles with a store's colour along their foot),
// drawn with Unity's immediate-mode GUI. Nothing here reads or changes anything: it only draws.
using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace SoloFlighter.Hoard.Editor
{
    /// <summary>How Hoard's window looks: the app's colours, fonts, boxes and buttons, in Unity's light or dark
    /// skin.</summary>
    public static class Look
    {
        // ---- colours: hoard/web/library.html's
        public static bool Dark { get { return EditorGUIUtility.isProSkin; } }
        public static Color Cave { get { return Dark ? Hex(0x211C18) : Hex(0xEEECE8); } }
        public static Color Ledge { get { return Dark ? Hex(0x2B2520) : Hex(0xFFFFFF); } }
        public static Color Stone { get { return Dark ? Hex(0x372F28) : Hex(0xE3DFD8); } }
        public static Color Seam { get { return Dark ? Hex(0x4A4037) : Hex(0xD2CCC3); } }
        public static Color Bone { get { return Dark ? Hex(0xF4EDE3) : Hex(0x211C18); } }
        public static Color Dust { get { return Dark ? Hex(0xB3A695) : Hex(0x6B6157); } }
        public static Color Gold { get { return Dark ? Hex(0xF0B429) : Hex(0xB07A00); } }
        public static Color GoldInk { get { return Dark ? Hex(0x2A1D00) : Hex(0xFFFFFF); } }
        public static Color GoldText { get { return Dark ? Hex(0xF0B429) : Hex(0x7A5100); } }
        public static Color Warn { get { return Dark ? Hex(0xFF9F6B) : Hex(0xB4531B); } }
        public static readonly Color BadgeBack = new Color(20 / 255f, 16 / 255f, 12 / 255f, 0.78f);
        public static readonly Color BadgeText = Hex(0xF4EDE3);

        static readonly Dictionary<string, int[]> StoreColours = new Dictionary<string, int[]>
        {   // dark, light
            { "Booth", new[] { 0xFF6259, 0xD8332B } }, { "Gumroad", new[] { 0xFF8AD8, 0xC8339A } },
            { "Jinxxy", new[] { 0x56D1DC, 0x07808B } }, { "Payhip", new[] { 0x95A0FF, 0x5360D6 } },
            { "Itch", new[] { 0x7ED67A, 0x2B7F35 } }, { "Local", new[] { 0xE8C26A, 0x8A6410 } },
        };

        /// <summary>A store's colour, as the app shows it (its tab, the line along its tiles' foot); gold for none.</summary>
        public static Color Store(string store)
        {
            int[] c;
            return store != null && StoreColours.TryGetValue(store, out c) ? Hex(c[Dark ? 0 : 1]) : Gold;
        }

        /// <summary>A colour from 0xRRGGBB.</summary>
        public static Color Hex(int rgb)
        {
            return new Color(((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f, 1);
        }

        /// <summary>A colour, see-through by a.</summary>
        public static Color Alpha(Color c, float a) { c.a = a; return c; }

        /// <summary>A picture's stand-in, as the app's: a soft colour of its own for each product.</summary>
        public static Color Placeholder(string seed)
        {
            int h = 0;
            foreach (char ch in seed ?? "") h = unchecked(h * 31 + ch);
            float hue = ((h % 360) + 360) % 360 / 360f;
            return Hsl(hue, 0.28f, Dark ? 0.30f : 0.82f);
        }

        /// <summary>A colour from hue, saturation and lightness.</summary>
        static Color Hsl(float h, float s, float l)
        {
            float q = l < 0.5f ? l * (1 + s) : l + s - l * s, p = 2 * l - q;
            Func<float, float> f = t =>
            {
                t = t < 0 ? t + 1 : t > 1 ? t - 1 : t;
                return t < 1 / 6f ? p + (q - p) * 6 * t : t < 0.5f ? q : t < 2 / 3f ? p + (q - p) * (2 / 3f - t) * 6 : p;
            };
            return new Color(f(h + 1 / 3f), f(h), f(h - 1 / 3f), 1);
        }

        // ---- drawing

        /// <summary>A filled rectangle, its corners rounded.</summary>
        public static void Fill(Rect r, Color c, float radius = 0)
        {
            if (Event.current.type != EventType.Repaint) return;
            GUI.DrawTexture(r, Texture2D.whiteTexture, ScaleMode.StretchToFill, true, 0, c, Vector4.zero, Vector4.one * radius);
        }

        /// <summary>A line around a rectangle, inside its edge.</summary>
        public static void Outline(Rect r, Color c, float width, float radius = 0)
        {
            if (Event.current.type != EventType.Repaint) return;
            GUI.DrawTexture(r, Texture2D.whiteTexture, ScaleMode.StretchToFill, true, 0, c, Vector4.one * width, Vector4.one * radius);
        }

        /// <summary>A picture filling a rectangle (cropped to it), its corners rounded.</summary>
        public static void Picture(Rect r, Texture t, float radius)
        {
            if (Event.current.type != EventType.Repaint || t == null) return;
            GUI.DrawTexture(r, t, ScaleMode.ScaleAndCrop, true, 0, Color.white, Vector4.zero, Vector4.one * radius);
        }

        /// <summary>A product's picture as the app's tiles show it: rounded, with its store's colour along the foot,
        /// or a stand-in with its initials while there's no picture.</summary>
        public static void Art(Rect r, Texture t, string store, string name, float radius = 12)
        {
            const float notch = 5;
            Fill(r, Store(store), radius);
            GUI.BeginClip(new Rect(r.x, r.y, r.width, r.height - notch));
            var inner = new Rect(0, 0, r.width, r.height);
            if (t != null) Picture(inner, t, radius);
            else
            {
                Fill(inner, Placeholder(name), radius);
                if (r.width >= 56)
                {
                    var s = Style("initials", Styles.Initials);
                    s.fontSize = Mathf.RoundToInt(Mathf.Clamp(r.width * 0.22f, 14, 44));
                    GUI.Label(new Rect(0, 0, r.width, r.height - notch), Initials(name), s);
                }
            }
            GUI.EndClip();
        }

        /// <summary>Up to two initials of a name, for a product with no picture.</summary>
        static string Initials(string name)
        {
            var letters = new List<char>();
            foreach (string word in (name ?? "").Split(new[] { ' ', '-', '_', '.', '(', ')', '[', ']', '【', '】' }, StringSplitOptions.RemoveEmptyEntries))
                if (letters.Count < 2 && char.IsLetterOrDigit(word[0])) letters.Add(char.ToUpperInvariant(word[0]));
            return new string(letters.ToArray());
        }

        /// <summary>A small badge on a tile's picture ("In project", "Update"), as wide as its words. Returns its width.</summary>
        public static float Badge(Vector2 at, string text, bool gold, bool rightAligned = false)
        {
            var s = Style("badge", Styles.Badge);
            float w = s.CalcSize(new GUIContent(text)).x + 14;
            var r = new Rect(rightAligned ? at.x - w : at.x, at.y, w, 18);
            Fill(r, gold ? Gold : BadgeBack, 6);
            s.normal.textColor = gold ? GoldInk : BadgeText;
            GUI.Label(r, text, s);
            return w;
        }

        /// <summary>How wide a badge with these words is.</summary>
        public static float BadgeWidth(string text) { return Style("badge", Styles.Badge).CalcSize(new GUIContent(text)).x + 14; }

        static readonly Dictionary<string, GUIStyle> boxes = new Dictionary<string, GUIStyle>();
        static readonly List<Texture2D> boxTextures = new List<Texture2D>();
        static bool boxesDark;

        /// <summary>A box for GUILayout (or GUIStyle.Draw) in the app's look: a rounded fill with a line round it, its
        /// contents padded. key: one per colouring.</summary>
        public static GUIStyle Box(string key, Color fill, Color line, int radius = 10, int padX = 12, int padY = 10)
        {
            if (boxesDark != Dark) { ReleaseBoxes(); boxesDark = Dark; }
            GUIStyle s;
            if (boxes.TryGetValue(key, out s) && s.normal.background != null) return s;
            int n = radius * 2 + 4;
            var t = new Texture2D(n, n, TextureFormat.RGBA32, false) { hideFlags = HideFlags.HideAndDontSave, wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            var px = new Color[n * n];
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    // distance from the rounded rectangle's edge (negative inside), for smooth corners
                    float cx = Mathf.Clamp(x + 0.5f, radius, n - radius), cy = Mathf.Clamp(y + 0.5f, radius, n - radius);
                    float d = Mathf.Sqrt((x + 0.5f - cx) * (x + 0.5f - cx) + (y + 0.5f - cy) * (y + 0.5f - cy)) - radius;
                    float inside = Mathf.Clamp01(0.5f - d), ring = Mathf.Clamp01(0.5f - d) - Mathf.Clamp01(0.5f - (d + 1));
                    Color c = line.a > 0 ? Color.Lerp(fill, line, ring / Mathf.Max(inside, 0.0001f)) : fill;
                    c.a *= inside;
                    px[y * n + x] = c;
                }
            t.SetPixels(px);
            t.Apply();
            boxTextures.Add(t);
            s = new GUIStyle { border = new RectOffset(radius + 1, radius + 1, radius + 1, radius + 1),
                               padding = new RectOffset(padX, padX, padY, padY), margin = new RectOffset(0, 0, 3, 3) };
            s.normal.background = t;
            boxes[key] = s;
            return s;
        }

        /// <summary>Free the boxes' textures (when the skin changes, or the window closes).</summary>
        static void ReleaseBoxes()
        {
            foreach (var t in boxTextures) if (t != null) UnityEngine.Object.DestroyImmediate(t);
            boxTextures.Clear();
            boxes.Clear();
        }

        /// <summary>A diamond in a store's colour, as the app marks its stores.</summary>
        public static void Dot(Vector2 centre, Color c, float size = 7)
        {
            if (Event.current.type != EventType.Repaint) return;
            var m = GUI.matrix;
            GUIUtility.RotateAroundPivot(45, centre);
            Fill(new Rect(centre.x - size / 2, centre.y - size / 2, size, size), c, 2);
            GUI.matrix = m;
        }

        /// <summary>A kind of button.</summary>
        public enum Kind { Ghost, Primary, Pill, PillOn }

        /// <summary>A button as the app draws them: Ghost (ledge, with a seam), Primary (gold), or a filter Pill (gold
        /// when it's on).</summary>
        public static bool Button(Rect r, GUIContent text, Kind kind)
        {
            bool hover = GUI.enabled && r.Contains(Event.current.mousePosition);
            if (Event.current.type == EventType.Repaint)
            {
                float radius = kind == Kind.Pill || kind == Kind.PillOn ? r.height / 2 : 8;
                Color back = kind == Kind.Primary || kind == Kind.PillOn ? Gold : hover ? Stone : Ledge;
                if (hover && (kind == Kind.Primary || kind == Kind.PillOn)) back = Color.Lerp(back, Color.white, 0.08f);
                if (!GUI.enabled) back = Alpha(back, 0.5f);
                Fill(r, back, radius);
                if (kind == Kind.Ghost || kind == Kind.Pill) Outline(r, Alpha(Seam, GUI.enabled ? 1 : 0.5f), 1, radius);
                var s = Style("button", Styles.ButtonText);
                Color ink = kind == Kind.Primary || kind == Kind.PillOn ? GoldInk : Bone;
                s.normal.textColor = GUI.enabled ? ink : Alpha(ink, 0.5f);
                GUI.Label(r, new GUIContent(text.text), s);
            }
            return GUI.Button(r, new GUIContent("", text.tooltip), GUIStyle.none);
        }

        /// <summary>A button with words.</summary>
        public static bool Button(Rect r, string text, Kind kind = Kind.Ghost) { return Button(r, new GUIContent(text), kind); }

        /// <summary>The width a button needs for its words.</summary>
        public static float ButtonWidth(string text) { return Style("button", Styles.ButtonText).CalcSize(new GUIContent(text)).x + 24; }

        public const float ButtonHeight = 26;

        /// <summary>A button in a GUILayout row.</summary>
        public static bool LayoutButton(string text, Kind kind = Kind.Ghost, string tooltip = null)
        {
            var r = GUILayoutUtility.GetRect(ButtonWidth(text), ButtonHeight, GUILayout.Width(ButtonWidth(text)), GUILayout.Height(ButtonHeight));
            return Button(r, new GUIContent(text, tooltip), kind);
        }

        // ---- text styles, made once for each skin

        /// <summary>The text styles the window uses.</summary>
        public enum Styles { Body, Dust, Small, Name, Title, Heading, HeadingDust, Badge, ButtonText, Initials, Tab, TabCount, Section, Wrapped, Centered }

        static readonly Dictionary<string, GUIStyle> styles = new Dictionary<string, GUIStyle>();
        static bool stylesDark;

        /// <summary>A text style in the app's colours. key: one per use whose colour or size is changed while drawing.</summary>
        public static GUIStyle Style(string key, Styles kind)
        {
            if (stylesDark != Dark) { styles.Clear(); stylesDark = Dark; }
            GUIStyle s;
            if (styles.TryGetValue(key, out s)) return s;
            s = new GUIStyle(EditorStyles.label) { richText = false, clipping = TextClipping.Clip, wordWrap = false };
            Color ink = Bone;
            switch (kind)
            {
                case Styles.Dust: ink = Dust; break;
                case Styles.Small: ink = Dust; s.fontSize = 11; break;
                case Styles.Name: s.fontStyle = FontStyle.Bold; s.fontSize = 12; s.wordWrap = true; s.alignment = TextAnchor.UpperLeft; break;
                case Styles.Title: s.fontStyle = FontStyle.Bold; s.fontSize = 16; s.wordWrap = true; break;
                case Styles.Heading: s.fontStyle = FontStyle.Bold; s.fontSize = 18; break;
                case Styles.HeadingDust: ink = Dust; s.fontStyle = FontStyle.Bold; s.fontSize = 18; break;
                case Styles.Badge: s.fontStyle = FontStyle.Bold; s.fontSize = 10; s.alignment = TextAnchor.MiddleCenter; s.padding = new RectOffset(0, 0, 0, 1); break;
                case Styles.ButtonText: s.fontStyle = FontStyle.Bold; s.fontSize = 12; s.alignment = TextAnchor.MiddleCenter; s.padding = new RectOffset(0, 0, 0, 1); break;
                case Styles.Initials: ink = Alpha(Bone, 0.85f); s.fontStyle = FontStyle.Bold; s.alignment = TextAnchor.MiddleCenter; break;
                case Styles.Tab: ink = Dust; s.fontStyle = FontStyle.Bold; s.fontSize = 12; s.alignment = TextAnchor.MiddleLeft; break;
                case Styles.TabCount: ink = Dust; s.fontSize = 11; s.alignment = TextAnchor.MiddleLeft; break;
                case Styles.Section: ink = Dust; s.fontStyle = FontStyle.Bold; s.fontSize = 11; break;
                case Styles.Wrapped: s.wordWrap = true; break;
                case Styles.Centered: ink = Dust; s.wordWrap = true; s.alignment = TextAnchor.UpperCenter; break;
            }
            s.normal.textColor = s.hover.textColor = s.active.textColor = s.focused.textColor = ink;
            styles[key] = s;
            return s;
        }

        /// <summary>A text style, made once for each skin.</summary>
        public static GUIStyle Style(Styles kind) { return Style(kind.ToString(), kind); }

        static GUIStyle searchField;

        /// <summary>A text field with nothing of its own to draw (a plain style, not the editor's field): the search
        /// box's rounded ledge is drawn under it.</summary>
        public static GUIStyle SearchField
        {
            get
            {
                if (searchField != null && stylesDark == Dark) return searchField;
                var s = new GUIStyle { font = EditorStyles.label.font, fontSize = 12, alignment = TextAnchor.MiddleLeft, clipping = TextClipping.Clip,
                                       wordWrap = false, padding = new RectOffset(0, 0, 0, 0) };
                foreach (var state in new[] { s.normal, s.hover, s.focused, s.active, s.onNormal, s.onHover, s.onFocused, s.onActive })
                    state.textColor = Bone;
                return searchField = s;
            }
        }

        // ---- the logo

        static Texture2D logoDark, logoLight;

        /// <summary>Hoard's logo (the boxes and the word, 226 × 64 as the app draws it), for this skin.</summary>
        public static Texture2D Logo
        {
            get
            {
                if (Dark) return logoDark != null ? logoDark : (logoDark = FromPng(LogoDarkPng));
                return logoLight != null ? logoLight : (logoLight = FromPng(LogoLightPng));
            }
        }

        /// <summary>Draw the logo this tall at a point; just the boxes when compact. Returns the width it took.</summary>
        public static float DrawLogo(Vector2 at, float height, bool compact)
        {
            var t = Logo;
            float full = height * 226 / 64f, w = compact ? height : full;
            if (t != null && Event.current.type == EventType.Repaint)
                GUI.DrawTextureWithTexCoords(new Rect(at.x, at.y, w, height), t, new Rect(0, 0, w / full, 1), true);
            return w;
        }

        /// <summary>A texture from a PNG, as base64.</summary>
        static Texture2D FromPng(string base64)
        {
            var t = new Texture2D(2, 2, TextureFormat.RGBA32, false) { hideFlags = HideFlags.HideAndDontSave, filterMode = FilterMode.Bilinear };
            try { t.LoadImage(Convert.FromBase64String(base64)); }
            catch (Exception) { UnityEngine.Object.DestroyImmediate(t); return null; }
            return t;
        }

        /// <summary>Let go of the textures made here (a window closing).</summary>
        public static void Release()
        {
            foreach (var t in new[] { logoDark, logoLight })
                if (t != null) UnityEngine.Object.DestroyImmediate(t);
            logoDark = logoLight = null;
            ReleaseBoxes();
        }

        // The logo, drawn from scripts/site_chrome.py's LOGO at twice its size (452 × 128) with the word in Bone (dark)
        // or Cave's ink (light), in 64 colours: the package ships code only.
        const string LogoDarkPng = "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";
        const string LogoLightPng = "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";
    }
}
