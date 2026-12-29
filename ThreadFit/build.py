"""Build local release libraries. No downloads, no global environment changes."""
from pathlib import Path
import os, subprocess as sp, sys, shutil
ROOT=Path(__file__).resolve().parent
def build_mac():
    import platform
    if platform.machine() != 'arm64':
        raise SystemExit('Use arm64 Python on Apple Silicon for the CPU build.')
    if '--opengl' in sys.argv:
        raise SystemExit('--opengl requires the Windows build. Run build.py for macOS CPU libraries.')
    src = ROOT / 'runtime/src'
    target = os.environ.get('MACOSX_DEPLOYMENT_TARGET') or '11.0'
    for name, sources in [('ThreadFit', ['Flow.cpp', 'Surfaces.cpp']),
                          ('Crowd', ['Crowd.cpp']),
                          ('Accelerated', ['Flow.cpp', 'Surfaces.cpp']),
                          ('Priority', ['Crowd.cpp'])]:
        lib = f'lib{name}.dylib'
        flags = ['-DFAST_TIER'] if name in ('Accelerated', 'Priority') else []
        sp.run(['xcrun', 'clang++', '-std=c++17', '-O3', '-arch', 'arm64',
                '-mmacosx-version-min=' + target, '-ffp-contract=off', '-DFIT_SCALAR', '-fvisibility=hidden',
                '-dynamiclib', '-install_name', '@rpath/' + lib,
                *flags, *sources, '-o', lib], cwd=src, check=True)
    print('ThreadFit macOS arm64 CPU build OK')

def main():
    if sys.platform == 'darwin':
        return build_mac()
    if os.name!='nt' or sys.maxsize<2**32:
        raise SystemExit('Use 64-bit Python on Windows x64 with AVX2 and Visual Studio C++ tools.')
    env=os.environ.copy()
    pre=''
    if not (env.get('VSCMD_ARG_TGT_ARCH')=='x64' and shutil.which('cl.exe')):
        pf=Path(env.get('ProgramFiles(x86)','C:/Program Files (x86)'))
        vs=pf/'Microsoft Visual Studio'
        options=[]
        locate=vs/'Installer/vswhere.exe'
        if locate.is_file():
            found=sp.check_output([str(locate),'-latest','-products','*','-requires','Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath','-utf8']).decode('utf-8-sig').strip()
            if found:options.append(Path(found))
        options += [vs/'2022/BuildTools']
        vc=next((p/'VC/Auxiliary/Build/vcvars64.bat' for p in options if (p/'VC/Auxiliary/Build/vcvars64.bat').is_file()),None)
        if not vc:raise SystemExit('Install MSVC x64 C++ + Windows SDK or run in an x64 Native Tools prompt.')
        env['PATH']=os.path.expandvars(r'%SystemRoot%\System32;%SystemRoot%;%SystemRoot%\System32\WindowsPowerShell\v1.0')
        pre='call "'+str(vc)+'" >nul && '
    cmd=pre+'call build-crowd.cmd && call build-accelerated.cmd'
    if '--opengl' in sys.argv:cmd+=r' && cd ..\optional && call build.cmd'
    sp.run(cmd,shell=True,cwd=ROOT/'runtime',env=env,check=True)
    for name in ('ThreadFit','Crowd','Accelerated','Priority'):
        if not (ROOT/'runtime/src'/(name+'.dll')).is_file():raise RuntimeError(name)
    print('ThreadFit build OK')
if __name__=='__main__':main()
