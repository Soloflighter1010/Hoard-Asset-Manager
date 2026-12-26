// A picture of your scene for Hoard's Projects (Hoard's issue #775). As Unity closes, and when you save a scene, what
// the Scene view shows is drawn once more, small and without its grid and handles, and kept in Hoard's own folder
// (project-scenes/<id>.jpg: Core/ScenePicture.cs), where Hoard shows it on the project's tile. Nothing is written in the
// project, nothing in the scene changes, and nothing is sent anywhere. Hoard > Show the Scene in Hoard's Projects turns
// it off. Whatever goes wrong here is let go: it never keeps Unity from closing or a scene from being saved.
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace SoloFlighter.Hoard.Editor
{
    /// <summary>Takes the picture of the scene that Hoard shows for this project.</summary>
    [InitializeOnLoad]
    public static class SceneShot
    {
        const string MenuName = "Hoard/Show the Scene in Hoard's Projects";
        const string OffPref = "SoloFlighter.Hoard.NoScenePicture";
        const double Apart = 60;   // seconds between two taken as you save: saving often costs nothing

        static double lastAt = -Apart;
        static bool waiting;

        static SceneShot()
        {
            if (Application.isBatchMode) return;
            EditorApplication.wantsToQuit += OnQuit;
            EditorSceneManager.sceneSaved += OnSaved;
        }

        /// <summary>Whether it's taken: until you turn it off, for every project you open.</summary>
        static bool On { get { return !EditorPrefs.GetBool(OffPref, false); } }

        /// <summary>Turn it on (and take one now) or off (and delete this project's).</summary>
        [MenuItem(MenuName, false, 40)]
        static void Toggle()
        {
            bool off = On;
            EditorPrefs.SetBool(OffPref, off);
            if (!off) { Take(); return; }
            try { File.Delete(FilePath()); }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)
            {
                Debug.LogWarning("Hoard: couldn't delete the picture of this project's scene: " + e.Message);
            }
        }

        /// <summary>The menu's tick.</summary>
        [MenuItem(MenuName, true)]
        static bool ToggleShown()
        {
            Menu.SetChecked(MenuName, On);
            return true;
        }

        /// <summary>Unity is asked to close: take one. Always lets it close.</summary>
        static bool OnQuit()
        {
            if (On) Take();
            return true;
        }

        /// <summary>A scene was saved: take one once Unity is done with that, if it's been a while since the last.</summary>
        static void OnSaved(Scene scene)
        {
            if (waiting || !On || EditorApplication.timeSinceStartup - lastAt < Apart) return;
            waiting = true;
            EditorApplication.delayCall += () => { waiting = false; Take(); };
        }

        /// <summary>This project's picture, in Hoard's own folder.</summary>
        static string FilePath()
        {
            return ScenePicture.FileFor(HoardLocation.DataDir(), Directory.GetCurrentDirectory(),
                                        Application.platform == RuntimePlatform.WindowsEditor);
        }

        /// <summary>Draw what the Scene view shows, and keep it if there's something in it. The last one stays when there
        /// isn't, or when it can't be drawn just now.</summary>
        static void Take()
        {
            try
            {
                if (EditorApplication.isPlayingOrWillChangePlaymode || BuildPipeline.isBuildingPlayer) return;
                if (SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null) return;
                if (!Directory.Exists(HoardLocation.DataDir())) return;   // (Hoard isn't on this computer)
                var view = SceneView.lastActiveSceneView;
                if (view == null || view.camera == null) return;
                byte[] picture = Draw(view.camera);
                lastAt = EditorApplication.timeSinceStartup;
                if (picture != null) JsonBuild.WriteFile(FilePath(), picture);
            }
            catch (Exception e)
            {
                Debug.LogWarning("Hoard: couldn't take a picture of the scene for Hoard's Projects: " + e.Message);
            }
        }

        /// <summary>A JPEG of what a camera sees, drawn by another just like it that's gone again after; null when nothing
        /// is in sight of it.</summary>
        static byte[] Draw(Camera seen)
        {
            GameObject held = null;
            RenderTexture target = null, before = RenderTexture.active;
            Texture2D copy = null;
            try
            {
                // (not a part of any scene: never saved, listed or undone)
                held = EditorUtility.CreateGameObjectWithHideFlags("Hoard's picture", HideFlags.HideAndDontSave, typeof(Camera));
                var camera = held.GetComponent<Camera>();
                camera.enabled = false;
                camera.CopyFrom(seen);
                camera.cameraType = CameraType.SceneView;   // (what you've hidden with the Hierarchy's eye stays hidden)
                if (seen.scene.IsValid()) camera.scene = seen.scene;   // (a prefab that's open by itself)
                camera.transform.SetPositionAndRotation(seen.transform.position, seen.transform.rotation);
                camera.allowHDR = false;
                camera.rect = new Rect(0, 0, 1, 1);
                target = RenderTexture.GetTemporary(ScenePicture.Wide, ScenePicture.Tall, 24, RenderTextureFormat.ARGB32,
                                                    RenderTextureReadWrite.Default, 4);
                camera.targetTexture = target;
                camera.ResetProjectionMatrix();             // (its own shape, not the Scene view's)
                camera.ResetWorldToCameraMatrix();
                camera.aspect = (float)ScenePicture.Wide / ScenePicture.Tall;
                if (!SeesSomething(camera)) return null;
                camera.Render();
                camera.targetTexture = null;
                RenderTexture.active = target;
                copy = new Texture2D(ScenePicture.Wide, ScenePicture.Tall, TextureFormat.RGB24, false) { hideFlags = HideFlags.HideAndDontSave };
                copy.ReadPixels(new Rect(0, 0, ScenePicture.Wide, ScenePicture.Tall), 0, 0, false);
                return ScenePicture.Blank(copy.GetRawTextureData()) ? null : copy.EncodeToJPG(85);
            }
            finally
            {
                RenderTexture.active = before;
                if (held != null) UnityEngine.Object.DestroyImmediate(held);   // (before what it draws in is let go)
                if (target != null) RenderTexture.ReleaseTemporary(target);
                if (copy != null) UnityEngine.Object.DestroyImmediate(copy);
            }
        }

        /// <summary>Is anything that can be drawn in sight of a camera?</summary>
        static bool SeesSomething(Camera camera)
        {
            var planes = GeometryUtility.CalculateFrustumPlanes(camera);
            foreach (var scene in ScenesOf(camera))
                foreach (var root in scene.GetRootGameObjects())
                    foreach (var drawn in root.GetComponentsInChildren<Renderer>())
                        if (drawn.enabled && GeometryUtility.TestPlanesAABB(planes, drawn.bounds)) return true;
            return false;
        }

        /// <summary>The scenes a camera draws: the prefab's own when one is open by itself, else every one that's
        /// loaded.</summary>
        static IEnumerable<Scene> ScenesOf(Camera camera)
        {
            if (camera.scene.IsValid()) { yield return camera.scene; yield break; }
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                var scene = SceneManager.GetSceneAt(i);
                if (scene.isLoaded) yield return scene;
            }
        }
    }
}
