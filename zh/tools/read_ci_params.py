# -*- coding: utf-8 -*-
import io, glob, os

for p in sorted(glob.glob('.github/workflows/*.yml')):
    s = io.open(p, encoding='utf-8', errors='replace').read()
    if 'cmake' not in s.lower():
        continue
    print('###', p)
    for l in s.splitlines():
        low = l.lower()
        if any(k in low for k in ['cmake', 'configure', 'build', 'arch', 'generator', 'vcpkg',
                                  'submodule', 'compiler', 'sdk', 'runs-on', 'artifact']):
            print('   ', l.rstrip()[:150])
    print()
