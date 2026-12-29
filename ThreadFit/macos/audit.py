"""Check the architecture and C exports for the macOS bindings."""
from pathlib import Path
import re
import subprocess as sp

root = Path(__file__).resolve().parents[1]
required = set()
for name in ('Runtime', 'LayerPair', 'Layers'):
    source = (root / 'unity' / f'ThreadFit{name}.cs').read_text()
    required.update(re.findall(r'extern\s+\w+\s+(fit_\w+)\(', source))
# Managed overload fit_pose_planes specifies EntryPoint="fit_pose".
required.discard('fit_pose_planes')
required = {s for s in required if not s.startswith('fit_pool_')}
for name in ('Accelerated', 'ThreadFit', 'Crowd', 'Priority'):
    path = root / 'runtime/src' / f'lib{name}.dylib'
    sp.run(['lipo', path, '-verify_arch', 'arm64'], check=True)
    exports = set(sp.check_output(['nm', '-gUj', path], text=True).split())
    wanted = required if name in ('ThreadFit', 'Accelerated') else {
        'fit_team_open', 'fit_team_close', 'fit_team_step', 'fit_team_stream',
        'fit_team_ready', 'fit_team_sizeof_job'}
    missing = {s for s in wanted if '_'+s not in exports}
    if missing:
        raise RuntimeError((name, missing))
    print(path.name, 'arm64 PASS', len(wanted), 'required exports')
