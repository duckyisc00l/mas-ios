# Monika After Story is made for Ren'Py 6.99.12.4. The iPhone build uses Ren'Py 7.4.11 (the oldest Ren'Py
# that can make an iPhone app from the command line). Small shims for what changed between them.

init -2000 python:
    import sys as _compat_sys
    # 6.99 gave every named store ("python in X") a global called store; some MAS classes rely on it
    for _compat_name, _compat_d in list(renpy.python.store_dicts.items()):
        if "store" not in _compat_d:
            _compat_d["store"] = _compat_sys.modules["store"]

init -2000 python:
    # If the game ever got an upright window anyway (seen on an iPhone on iOS 26: the game drawn small in a
    # corner), ask iOS to re-check which way the app may face; SDL then resizes and Ren'Py redraws to fit.
    def _compat_fix_orientation():
        try:
            import pygame_sdl2 as _pg
            w, h = _pg.display.get_size()
            if w >= h:
                return
            from pyobjus import autoclass
            app = autoclass("UIApplication").sharedApplication()
            for win in app.windows.allObjects() if hasattr(app.windows, "allObjects") else []:
                vc = win.rootViewController
                if vc is not None and hasattr(vc, "setNeedsUpdateOfSupportedInterfaceOrientations"):
                    vc.setNeedsUpdateOfSupportedInterfaceOrientations()
            autoclass("UIViewController").attemptRotationToDeviceOrientation()
        except Exception as e:
            renpy.log("orientation fix: %r" % (e,))

    _compat_orient_last = [0.0]
    def _compat_orient_tick():
        import time
        if time.time() - _compat_orient_last[0] > 2.0:
            _compat_orient_last[0] = time.time()
            _compat_fix_orientation()

    if renpy.ios:
        import os
        os.environ.setdefault("SDL_IOS_ORIENTATIONS", "LandscapeLeft LandscapeRight")
        config.periodic_callbacks.append(_compat_orient_tick)
