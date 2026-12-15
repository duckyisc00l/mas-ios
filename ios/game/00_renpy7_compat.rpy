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

    def _v(x):
        # pyobjus gives some Objective-C properties as methods: call them to get the value
        return x() if type(x).__name__ == "ObjcMethod" else x

    def _compat_fix_orientation():
        import pygame_sdl2 as _pg
        w, h = _pg.display.get_size()
        if w >= h:
            return
        _compat_orient_state["tries"] += 1
        quiet = _compat_orient_state["tries"] > 40   # keep fixing, but stop filling the log
        try:
            from pyobjus import autoclass
            from pyobjus.objc_py_types import NSRect, NSPoint, NSSize
            app = autoclass("UIApplication").sharedApplication()
            wins = _v(app.windows)
            n = wins.count()
            done = 0
            for i in range(n):
                win = wins.objectAtIndex_(i)
                # 1) ask iOS (16+) to turn the app's scene back to landscape (LiveContainer's own scene
                #    allows upright, so iOS may turn it upright, e.g. on the main menu)
                try:
                    scene = _v(win.windowScene)
                    if scene is not None:
                        prefs = autoclass("UIWindowSceneGeometryPreferencesIOS").alloc().initWithInterfaceOrientations_(8 | 16)
                        scene.requestGeometryUpdateWithPreferences_errorHandler_(prefs, None)
                except Exception as e:
                    if not quiet:
                        _compat_orient_log("geometry request failed: %r" % (e,))
                # 2) if the window is still upright-sized, swap its width and height
                f = _v(win.frame)
                fw, fh = f.size.width, f.size.height
                if fw < fh:
                    r = NSRect(NSPoint(0, 0), NSSize(fh, fw))
                    win.setFrame_(r)
                    vc = _v(win.rootViewController)
                    if vc is not None:
                        view = _v(vc.view)
                        view.setFrame_(r)
                        view.setNeedsLayout()
                        view.layoutIfNeeded()
                    done += 1
            if not quiet:
                _compat_orient_log("SDL window %dx%d (upright); asked iOS for landscape, swapped %d of %d UIWindow frames" % (w, h, done, n))
            if done:
                _compat_orient_state["swapped"] = True
        except Exception as e:
            if not quiet:
                _compat_orient_log("fix failed: %r" % (e,))

    def _compat_orient_tick():
        import time
        if time.time() - _compat_orient_state["last"] > 0.5:
            _compat_orient_state["last"] = time.time()
            try:
                _compat_fix_orientation()
            except Exception as e:
                _compat_orient_log("tick failed: %r" % (e,))

    if renpy.ios:
        import os
        os.environ.setdefault("SDL_IOS_ORIENTATIONS", "LandscapeLeft LandscapeRight")
        config.periodic_callbacks.append(_compat_orient_tick)

init -1999 python:
    # On a phone, Ren'Py picks the "small"/"touch"/"mobile" screen variants. DDLC and MAS only design their
    # screens for PC (the phone variants come from Ren'Py's template and put the dialogue above the text box,
    # shrink the main menu, and so on). Use the PC layout, exactly as on a computer.
    if renpy.ios:
        config.variants = [ "large", "pc", None ]
