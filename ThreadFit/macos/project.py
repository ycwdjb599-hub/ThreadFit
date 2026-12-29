"""Generate a disposable Unity project and optionally build and run its arm64 Player."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess as sp

here = Path(__file__).resolve().parent
root = here.parent


def prepare(project):
    project.mkdir(parents=True, exist_ok=False)
    assets = project / 'Assets'
    (assets / 'Plugins').mkdir(parents=True)
    (project / 'ProjectSettings').mkdir()
    (project / 'Packages').mkdir()
    (project / 'Packages/manifest.json').write_text('{"dependencies":{}}')
    (project / 'ProjectSettings/ProjectVersion.txt').write_text('m_EditorVersion: 2022.3.62f3c1\n')
    shutil.copy(root / 'runtime/src/libAccelerated.dylib', assets / 'Plugins')
    for script in ['ThreadFitRuntime.cs', 'ThreadFitLayerPair.cs', 'ThreadFitLayers.cs', 'ThreadFitSmoke.cs']:
        shutil.copy(root / 'unity' / script, assets)
    shutil.copy(here / 'MacRunner.cs', assets)
    shutil.copytree(here / 'Editor', assets / 'Editor')
    (assets / 'csc.rsp').write_text('-define:THREADFIT_PLAYER_SMOKE')


def run_player(project, data):
    unity = Path(os.environ.get('UNITY_CONTENTS', '/Applications/Unity/Unity.app/Contents'))
    sp.run([unity / 'MacOS/Unity', '-batchmode', '-nographics', '-quit', '-projectPath', project,
            '-executeMethod', 'MacBuild.Run', '-logFile', project / 'build.log'], check=True)
    app = project / 'Build/MacSmoke.app/Contents'
    binary = app / 'MacOS/MacSmoke'
    plugins = list((app / 'PlugIns').rglob('libAccelerated.dylib'))
    if len(plugins) != 1:
        raise RuntimeError(f'Expected one libAccelerated.dylib in {app}/PlugIns')
    for path in (binary, app / 'Frameworks/UnityPlayer.dylib', plugins[0]):
        arch = sp.check_output(['lipo', '-archs', path], text=True).strip()
        if arch != 'arm64':
            raise RuntimeError(f'{path.name}: expected arm64, got {arch}')
        print(path.name, arch, flush=True)
    log = project / 'player.log'
    sp.run(['arch', '-arm64', binary, '-batchmode', '-logFile', log],
           env=dict(os.environ, THREADFIT_DATA=str(data)), timeout=120, check=True)
    output = log.read_text(errors='replace')
    if 'THREADFIT PLAYER PASS' not in output:
        raise RuntimeError(f'Player did not finish the smoke test. See {log}')
    print('\n'.join(line for line in output.splitlines() if line.startswith('THREADFIT ')))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path, help='New project directory')
    parser.add_argument('--player', type=Path, metavar='DATA', help='Run with the check.py output directory')
    args = parser.parse_args()
    if args.player and not all((args.player / name).is_dir() for name in ('fitted', 'bed', 'courier')):
        parser.error('--player needs the check.py output directory containing fitted, bed and courier')
    project = args.project.resolve()
    prepare(project)
    if args.player:
        run_player(project, args.player.resolve())
