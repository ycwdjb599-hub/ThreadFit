#!/bin/bash
set -eu
U=${UNITY_CONTENTS:-/Applications/Unity/Unity.app/Contents}
sdk=$(dotnet --list-sdks | tail -1 | sed -E 's/^([^ ]+) \[(.*)\]$/\2\/\1/')
out=$(mktemp -d)
trap 'rm -f "$out/editor.dll" "$out/player.dll" && rmdir "$out"' EXIT
cd "$(dirname "$0")/.."
compile() {
    dotnet "$sdk/Roslyn/bincore/csc.dll" -nologo -langversion:9 -nostdlib -target:library \
      -r:"$U/NetStandard/ref/2.1.0/netstandard.dll" \
      unity/ThreadFit{Runtime,LayerPair,Layers,Smoke}.cs macos/MacRunner.cs "$@"
}
compile -r:"$U/Managed/UnityEngine/UnityEngine.CoreModule.dll" -define:UNITY_EDITOR,UNITY_EDITOR_OSX -r:"$U/Managed/UnityEditor.dll" -r:"$U/Managed/UnityEngine/UnityEngine.dll" macos/Editor/MacBuild.cs -out:"$out/editor.dll"
compile -r:"$U/PlaybackEngines/MacStandaloneSupport/Variations/mono/Managed/UnityEngine.CoreModule.dll" -define:UNITY_STANDALONE_OSX,THREADFIT_PLAYER_SMOKE -out:"$out/player.dll"
echo 'PASS Unity Editor and Player reference compilation'
