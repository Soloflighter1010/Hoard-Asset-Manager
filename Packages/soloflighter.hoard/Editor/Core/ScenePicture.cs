// The picture of a project's scene that Hoard for Unity takes for Hoard's Projects (Hoard's issue #775): where it's kept,
// and whether there's anything to see in one. Editor/SceneShot.cs takes it. Plain C#, no Unity references.
using System;
using System.IO;
using System.Security.Cryptography;
using System.Text;

namespace SoloFlighter.Hoard
{
    /// <summary>A project's scene, as a picture for Hoard's Projects: its size, its file, and whether it shows
    /// anything.</summary>
    public static class ScenePicture
    {
        /// <summary>Its size: twice as wide as it's tall, as a project's tile in Hoard is.</summary>
        public const int Wide = 640, Tall = 320;

        /// <summary>Where a project's is kept: project-scenes/ in Hoard's own folder, never in the project.</summary>
        public static string FileFor(string dataDir, string projectPath, bool windows)
        {
            return Path.Combine(dataDir, "project-scenes", Id(Path.GetFullPath(projectPath), windows) + ".jpg");
        }

        /// <summary>A project's id: the first 16 hex digits of the SHA-256 of its folder's full path, as Hoard compares paths
        /// (on Windows: backslashes, and in lower case), so that Hoard finds it however the path was typed
        /// (hoard/vpm/listing.py's scene_id).</summary>
        public static string Id(string fullPath, bool windows)
        {
            string path = windows ? fullPath.Replace('/', '\\').ToLowerInvariant() : fullPath;
            path = path.TrimEnd(windows ? '\\' : '/');
            using (var sha = SHA256.Create())
            {
                var hash = sha.ComputeHash(Encoding.UTF8.GetBytes(path));
                var id = new StringBuilder();
                for (int i = 0; i < 8; i++) id.Append(hash[i].ToString("x2"));
                return id.ToString();
            }
        }

        /// <summary>Is there nothing to see in it? True when every dot (red, green, blue: a byte each) is about the same
        /// colour, as a view of nothing is.</summary>
        public static bool Blank(byte[] dots)
        {
            const int Near = 8;
            for (int channel = 0; channel < 3; channel++)
            {
                int least = 255, most = 0;
                for (int i = channel; i < dots.Length; i += 3)
                {
                    if (dots[i] < least) least = dots[i];
                    if (dots[i] > most) most = dots[i];
                    if (most - least > Near) return false;
                }
            }
            return true;
        }
    }
}
