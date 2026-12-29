using System;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEditor.Build.Reporting;
using UnityEngine;

public static class MacBuild {
    public static void Run() {
        const string path = "Assets/Plugins/libAccelerated.dylib";
        var plugin = (PluginImporter)AssetImporter.GetAtPath(path);
        var target = BuildTarget.StandaloneOSX;
        plugin.SetCompatibleWithAnyPlatform(false);
        plugin.SetCompatibleWithEditor(true);
        plugin.SetEditorData("OS", "OSX");
        plugin.SetEditorData("CPU", "ARM64");
        plugin.SetCompatibleWithPlatform(target, true);
        plugin.SetPlatformData(target, "CPU", "ARM64");
        plugin.SaveAndReimport();
        const string scene = "Assets/MacSmoke.unity";
        var empty = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        if (!EditorSceneManager.SaveScene(empty, scene)) throw new Exception(scene);
        PlayerSettings.productName = "MacSmoke";
        EditorUserBuildSettings.SetPlatformSettings(BuildPipeline.GetBuildTargetName(target), "Architecture", "arm64");
        var report = BuildPipeline.BuildPlayer(new[]{scene}, "Build/MacSmoke.app", target, BuildOptions.None);
        if (report.summary.result != BuildResult.Succeeded) throw new Exception("Build failed");
    }
}
