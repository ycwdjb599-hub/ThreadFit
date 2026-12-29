using UnityEngine;
using System;

static class MacRunner {
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Run() {
        try {
            ThreadFit.ThreadFitSmoke.Check();
            Debug.Log("THREADFIT PLAYER PASS");
            Application.Quit(0);
        } catch (Exception e) {
            Debug.LogException(e);
            Application.Quit(1);
        }
    }
}
