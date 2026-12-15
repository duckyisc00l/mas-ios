# Monika After Story is made for Ren'Py 6.99.12.4. The iPhone build uses Ren'Py 7.4.11 (the oldest Ren'Py
# that can make an iPhone app from the command line). Small shims for what changed between them.

init -2000 python:
    import sys as _compat_sys
    # 6.99 gave every named store ("python in X") a global called store; some MAS classes rely on it
    for _compat_name, _compat_d in list(renpy.python.store_dicts.items()):
        if "store" not in _compat_d:
            _compat_d["store"] = _compat_sys.modules["store"]
