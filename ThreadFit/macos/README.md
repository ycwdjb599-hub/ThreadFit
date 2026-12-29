# ThreadFit on Apple Silicon

Run these commands from the repository root on an Apple Silicon Mac with Xcode command line tools and native arm64 Python. The build uses the existing scalar C++ solver. The Python tests generate their own data. The optional Unity test builds a fresh project, checks that the Player, engine and bundled plugin are arm64, then runs the C# bindings.

## CPU 构建与回归

使用 Xcode 命令行工具和原生 arm64 Python，以下命令在仓库根目录开始执行。已有 NumPy 环境时可直接把 P 设为对应解释器的路径。每次运行使用新目录。

```bash
cd ThreadFit
R=$(mktemp -d)
python3 -m venv "$R/env"
P="$R/env/bin/python"
"$P" -m pip install numpy==2.3.5
"$P" -B build.py
"$P" -B macos/audit.py
"$P" -B check.py "$R/run" --bench
"$P" -B inspection/test_sleep.py
"$P" -B inspection/test_reference.py
"$P" -B inspection/test_reference.py Accelerated
"$P" -B macos/verify.py "$R/pair" > "$R/pair.json"
```

macOS 采用 clang++、C++17 和 FIT_SCALAR，关闭浮点收缩。默认部署目标为 macOS 11.0，可通过 MACOSX_DEPLOYMENT_TARGET 指定。部署目标表示编译配置，不代表所有系统版本均已实测。Windows 保留 MSVC、AVX2、原 DLL 名和可选的 OpenGL 构建。

四个动态库都放在 runtime/src。ThreadFit 和 Accelerated 编译 Flow 与 Surfaces，Crowd 和 Priority 调度多个独立实例。Accelerated 和 Priority 沿用 FAST_TIER。ctypes 按绝对路径加载。单件服装的工作线程池依赖 AVX2 八路投影，标量版使用串行求解。C# 请先检查 HasWorkerPool，标量版的 WorkerStatus 为 0，调用 LinkWorkers 会报不支持。多实例仍可用 Crowd。

verify.py 在 60 Hz、4 子步下驱动两个独立的 14×10 网格。两片相向受风，search_only_control 记录仅搜索支撑时的穿插。reference 和 accelerated 还利用已知的同拓扑对应点，逐帧检查最终显示三角形、锚点和坐标差。对应点 Y 差只反映单轴顺序。此测试不覆盖任意版型、帧间连续碰撞或自交。

单片计时预热 30 步，统计后续 600 步的 P50 和 P95。fit_step_ctypes 使用同参数独立实例，含跨语言开销。step_no_draw 含 Python 输入，draw_update 为 CPU 显示重建，total_wall 和 process_cpu 覆盖这两步。所有数值均以毫秒计，不含渲染。

如已安装 Blender，可用[多层接触检查](../docs/ORDERED.md)独立复查三件合成服装的表面相交和自交。

```bash
"$P" -B inspection/run_dress.py "$R/dress" --blender /Applications/Blender.app/Contents/MacOS/Blender --full
```

## Unity 2022.3 和独立 C# 测试

将 UNITY_CONTENTS 设为本机 Unity.app 中的 Contents 目录。需要已激活的编辑器和 Mac Standalone Mono 构建支持。以下命令使用上面 check.py 生成的 courier、bed 和 fitted 数据。生成器要求目标目录尚不存在。

```bash
export UNITY_CONTENTS=/Applications/Unity/Unity.app/Contents
"$P" -B macos/project.py "$R/Smoke" --player "$R/run"
```

成功时输出 THREADFIT PLAYER PASS。可查看工程内的 build.log 和 player.log。MacBuild 配置插件、保存空场景并构建 Apple Silicon Player。脚本核验主程序、UnityPlayer 和 libAccelerated 的架构后运行 Player。MacRunner 在测试完成时退出，仅用于独立测试工程。

如需直接验证原生 arm64 Editor，可以只生成工程，再运行以下命令。Intel Editor 可交叉构建 arm64 Player，但自身进程无法加载 arm64 插件。

```bash
"$P" -B macos/project.py "$R/EditorSmoke"
THREADFIT_DATA="$R/run" "$UNITY_CONTENTS/MacOS/Unity" -batchmode -nographics -quit \
  -projectPath "$R/EditorSmoke" -executeMethod ThreadFit.ThreadFitSmoke.Check -logFile "$R/editor.log"
```

独立 ABI 测试使用 arm64 .NET 9 SDK。最后一条命令使用本机 Unity 的 Editor 和 Mac Mono Player 引用编译绑定。

```bash
dotnet build macos/abi -o "$R/abi" --artifacts-path "$R/artifacts"
DYLD_LIBRARY_PATH="$PWD/runtime/src" dotnet "$R/abi/Smoke.dll" "$R/run/courier/Fabric.bytes"
bash macos/compile.sh
```

## 接入已有项目

复制 runtime/src/libAccelerated.dylib 到 Assets/Plugins，关闭 Any Platform，仅启用 macOS ARM64 Editor 和 Standalone。将 ThreadFitRuntime.cs、ThreadFitLayerPair.cs、ThreadFitLayers.cs 放进同一程序集。DllImport 使用 Accelerated。将同次生成的 Fabric.bytes 与 Fabric.mesh.bytes 作为两个 TextAsset 传入 ThreadFitRuntime，保持 60 Hz 固定步，首次 Step60 后读 Meshes，销毁时 Dispose。仿真采用米制、Z 向上，绑定负责 Unity 坐标转换。多件独立服装按 [ORDERED.md](../docs/ORDERED.md) 从内向外提交同一步的支撑面，检查最终显示面。

MIT © 2026 ThreadFit contributors。AC03 示例资产另有[本地研究条款](../../examples/ac03/sample/SAMPLE.md)。
