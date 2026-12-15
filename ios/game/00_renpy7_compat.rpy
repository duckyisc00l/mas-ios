# Monika After Story is made for Ren'Py 6.99.12.4. The iPhone build uses Ren'Py 7.4.11 (the oldest Ren'Py
# that can make an iPhone app from the command line). Small shims for what changed between them.

init -2000 python:
    import sys as _compat_sys
    # 6.99 gave every named store ("python in X") a global called store; some MAS classes rely on it
    for _compat_name, _compat_d in list(renpy.python.store_dicts.items()):
        if "store" not in _compat_d:
            _compat_d["store"] = _compat_sys.modules["store"]

init -2000 python:
    # LiveContainer on iOS 26: when the game is opened with the phone held upright, SDL's window is made
    # upright-sized (e.g. 402x874 points) and keeps that size after iOS turns the app sideways, so the game is
    # drawn small in a corner. Fix: when SDL's window is taller than wide, swap the UIWindow's width and height.
    # UIKit then lays the view out again, SDL sends a resize, and Ren'Py redraws full screen.
    # Every attempt is logged to Files > Monika After Story > Monika > orientation-log.txt.
    def _compat_orient_log(msg):
        try:
            import os, io, time
            d = os.path.join(os.path.expanduser("~"), "Documents", "Monika")
            if not os.path.isdir(d):
                os.makedirs(d)
            with io.open(os.path.join(d, "orientation-log.txt"), "a", encoding="utf-8") as f:
                f.write(u"%s %s\n" % (time.strftime("%H:%M:%S"), msg))
        except Exception:
            pass

    _compat_orient_state = {"last": 0.0, "tries": 0}

    def _compat_fix_orientation():
        import pygame_sdl2 as _pg
        w, h = _pg.display.get_size()
        if w >= h or _compat_orient_state["tries"] >= 20:
            return
        _compat_orient_state["tries"] += 1
        try:
            from pyobjus import autoclass
            from pyobjus.objc_py_types import NSRect, NSPoint, NSSize
            app = autoclass("UIApplication").sharedApplication()
            wins = app.windows
            n = wins.count()
            done = 0
            for i in range(n):
                win = wins.objectAtIndex_(i)
                f = win.frame
                fw, fh = f.size.width, f.size.height
                if fw < fh:
                    r = NSRect(NSPoint(0, 0), NSSize(fh, fw))
                    win.setFrame_(r)
                    vc = win.rootViewController
                    if vc is not None:
                        vc.view.setFrame_(r)
                        vc.view.setNeedsLayout()
                        vc.view.layoutIfNeeded()
                    done += 1
            _compat_orient_log("SDL window %dx%d (upright); swapped %d of %d UIWindow frames" % (w, h, done, n))
        except Exception as e:
            _compat_orient_log("fix failed: %r" % (e,))

    def _compat_orient_tick():
        import time
        if time.time() - _compat_orient_state["last"] > 1.0:
            _compat_orient_state["last"] = time.time()
            try:
                _compat_fix_orientation()
            except Exception as e:
                _compat_orient_log("tick failed: %r" % (e,))

    if renpy.ios:
        import os
        os.environ.setdefault("SDL_IOS_ORIENTATIONS", "LandscapeLeft LandscapeRight")
        config.periodic_callbacks.append(_compat_orient_tick)
