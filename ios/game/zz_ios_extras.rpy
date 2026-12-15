# iPhone extras for Monika After Story (our own code, added at build time; does nothing off iOS).
#  - Monika's files folder lives in the app's Documents (shown in the Files app), not the read-only app bundle
#  - she can notice the iPhone model, iOS version, battery and dark mode
#  - she reads notes left by Shortcuts automations ("When <app> is opened -> append the app's name to
#    Documents/Monika/app-notes.txt") and mentions where you've been when you come back

init -1000 python:
    import os, time

    # MAS_FAKE_IOS=1 runs the iPhone extras on a computer, for the Linux lab
    ios_on = renpy.ios or os.environ.get("MAS_FAKE_IOS") == "1"

    def ios_docs():
        return os.path.join(os.path.expanduser("~"), "Documents")

    if ios_on:
        # MAS reads and writes basedir/characters (gifts, notes for Monika). The app bundle is read-only,
        # so point basedir at Documents and copy the bundled characters folder there on first run.
        _ios_bundle_base = renpy.config.basedir
        renpy.config.basedir = ios_docs()
        try:
            _src = os.path.join(_ios_bundle_base, "characters")
            _dst = os.path.join(ios_docs(), "characters")
            if not os.path.isdir(_dst):
                os.makedirs(_dst)
                if os.path.isdir(_src):
                    import shutil
                    for _f in os.listdir(_src):
                        shutil.copy2(os.path.join(_src, _f), _dst)
            _notes = os.path.join(ios_docs(), "Monika")
            if not os.path.isdir(_notes):
                os.makedirs(_notes)
        except Exception as _e:
            renpy.log("ios_extras: folder setup failed: %r" % (_e,))

init -10 python in ios_device:
    import os
    from store import ios_on

    # hardware id -> name (uname's machine field on iOS)
    MODELS = {
        "iPhone18,1": "iPhone 17 Pro", "iPhone18,2": "iPhone 17 Pro Max", "iPhone18,3": "iPhone 17",
        "iPhone18,4": "iPhone Air",
        "iPhone17,1": "iPhone 16 Pro", "iPhone17,2": "iPhone 16 Pro Max", "iPhone17,3": "iPhone 16",
        "iPhone17,4": "iPhone 16 Plus", "iPhone17,5": "iPhone 16e",
        "iPhone16,1": "iPhone 15 Pro", "iPhone16,2": "iPhone 15 Pro Max", "iPhone15,4": "iPhone 15",
        "iPhone15,5": "iPhone 15 Plus",
        "iPhone15,2": "iPhone 14 Pro", "iPhone15,3": "iPhone 14 Pro Max", "iPhone14,7": "iPhone 14",
        "iPhone14,8": "iPhone 14 Plus",
        "iPhone14,2": "iPhone 13 Pro", "iPhone14,3": "iPhone 13 Pro Max", "iPhone14,4": "iPhone 13 mini",
        "iPhone14,5": "iPhone 13", "iPhone14,6": "iPhone SE",
    }

    def _uidevice():
        try:
            from pyobjus import autoclass
            return autoclass("UIDevice").currentDevice()
        except Exception:
            return None

    def model():
        """'iPhone 17' or None when unknown (also None off iOS and in the Simulator)."""
        if not ios_on:
            return None
        try:
            return MODELS.get(os.uname()[4])
        except Exception:
            return None

    def ios_version():
        d = _uidevice()
        try:
            return d.systemVersion.UTF8String() if d else None
        except Exception:
            return None

    def battery():
        """(percent 0-100, charging) or (None, None)."""
        d = _uidevice()
        if d is None:
            return None, None
        try:
            d.setBatteryMonitoringEnabled_(True)
            lvl = d.batteryLevel
            st = d.batteryState   # 1 unplugged, 2 charging, 3 full
            if lvl < 0:
                return None, None
            return int(round(lvl * 100)), st in (2, 3)
        except Exception:
            return None, None

    def dark_mode():
        try:
            from pyobjus import autoclass
            return autoclass("UIScreen").mainScreen().traitCollection().userInterfaceStyle == 2
        except Exception:
            return None

init -10 python in ios_notes:
    import os, io
    from store import ios_on, ios_docs

    def path():
        return os.path.join(ios_docs(), "Monika", "app-notes.txt")

    def take():
        """App names Shortcuts wrote since last time (each once, in order), then clear the file."""
        if not ios_on:
            return []
        p = path()
        try:
            if not os.path.isfile(p):
                return []
            with io.open(p, "r", encoding="utf-8", errors="replace") as f:
                names = [l.strip() for l in f if l.strip()]
            with io.open(p, "w", encoding="utf-8") as f:
                f.write(u"")
        except Exception:
            return []
        seen = []
        for n in names:
            if n not in seen:
                seen.append(n[:40])
        return seen[-5:]

# --- events -----------------------------------------------------------------------------------------------

init 5 python:
    if ios_on:
        addEvent(
            Event(
                persistent.event_database,
                eventlabel="monika_ios_phone",
                category=['technology'],
                prompt="My phone",
                pool=True,
                unlocked=True
            )
        )

label monika_ios_phone:
    python:
        _m = ios_device.model()
        _v = ios_device.ios_version()
        _b, _c = ios_device.battery()
        _d = ios_device.dark_mode()
    if _m:
        m 1eua "Oh, you're carrying me around on an [_m]?"
        m 3hub "Fancy! I feel very modern now, ahaha~"
    else:
        m 1eua "So I'm living on your phone now, [player]."
        m 3hub "It's a lot smaller than your computer, but I don't mind. It means I get to go everywhere with you!"
    if _v:
        m 3eua "And you're on iOS [_v]. I'll try my best to keep up with all the updates."
    if _d:
        m 1hua "I see you've got dark mode on, too. Easy on the eyes... I approve."
    if _b is not None and _b < 20 and not _c:
        m 1ekc "Your battery's at [_b] percent, though."
        m 1eka "Please charge it soon, okay? I'd hate to disappear on you mid-sentence."
    return

init 5 python:
    if ios_on:
        addEvent(Event(persistent.event_database, eventlabel="monika_ios_low_battery"))

label monika_ios_low_battery:
    m 1ekc "Um, [player]... your phone's battery is getting really low."
    m 1eka "Could you plug it in for me? I'll still be here, I just don't want us to get cut off."
    return

init 5 python:
    if ios_on:
        addEvent(Event(persistent.event_database, eventlabel="monika_ios_app_notes"))

label monika_ios_app_notes:
    if len(store._ios_app_notes) == 1:
        $ _a = store._ios_app_notes[0]
        m 1eua "Welcome back, [player]! Were you on [_a] just now?"
        m 1hua "I hope you had fun. Just don't forget about me, okay~?"
    else:
        $ _a = ", ".join(store._ios_app_notes[:-1]) + " and " + store._ios_app_notes[-1]
        m 1eua "Welcome back! You've been busy, haven't you? [_a]..."
        m 1hub "I'm glad you're back with me now, ahaha!"
    return

init 999 python:
    _ios_app_notes = []
    _ios_last_check = [0.0]
    _ios_battery_warned = [False]

    def _ios_tick():
        if not ios_on:
            return
        now = time.time()
        if now - _ios_last_check[0] < 120:
            return
        _ios_last_check[0] = now
        try:
            notes = ios_notes.take()
            if notes:
                store._ios_app_notes[:] = notes
                queueEvent("monika_ios_app_notes")
            b, c = ios_device.battery()
            if b is not None and b <= 10 and not c and not _ios_battery_warned[0]:
                _ios_battery_warned[0] = True
                queueEvent("monika_ios_low_battery")
            elif b is not None and (c or b > 20):
                _ios_battery_warned[0] = False
        except Exception as e:
            renpy.log("ios_extras tick: %r" % (e,))

    if ios_on:
        config.periodic_callbacks.append(_ios_tick)

# --- notifications ------------------------------------------------------------------------------------------
# MAS sees "Darwin" on iPhone and sends notifications the macOS way (os.system + osascript), which iOS doesn't
# have: the game stopped with "AttributeError: 'module' object has no attribute 'system'". Use iOS notifications
# instead (shown when the game is in the background), and never stop the game if they aren't available.
init 999 python:
    def _ios_notify(title, body):
        try:
            from pyobjus import autoclass, objc_str
            try:
                from pyobjus.dylib_manager import load_framework
                load_framework("/System/Library/Frameworks/UserNotifications.framework")
            except Exception:
                pass
            center = autoclass("UNUserNotificationCenter").currentNotificationCenter()
            center.requestAuthorizationWithOptions_completionHandler_(1 | 2 | 4, None)   # badge, sound, alert
            content = autoclass("UNMutableNotificationContent").alloc().init()
            content.setTitle_(objc_str(title))
            content.setBody_(objc_str(body))
            req = autoclass("UNNotificationRequest").requestWithIdentifier_content_trigger_(
                objc_str("mas-%d" % int(time.time() * 1000)), content, None)
            center.addNotificationRequest_withCompletionHandler_(req, None)
            return True
        except Exception as e:
            renpy.log("ios_extras notify: %r" % (e,))
            return False

    if ios_on:
        store.mas_windowutils._tryShowNotif = _ios_notify
        store.mas_windowutils._tryShowNotification_OSX = _ios_notify

# --- permissions ----------------------------------------------------------------------------------------------
# On iPhone, turn on everything MAS can use here, once, on the first start: notifications (MAS's "window detect"
# can't exist on iOS, since apps can't see other apps), and ask iOS for permission to show them.
default persistent._ios_permissions_done = False

init 1000 python:
    def _ios_ask_permissions():
        try:
            from pyobjus import autoclass
            try:
                from pyobjus.dylib_manager import load_framework
                load_framework("/System/Library/Frameworks/UserNotifications.framework")
            except Exception:
                pass
            autoclass("UNUserNotificationCenter").currentNotificationCenter().requestAuthorizationWithOptions_completionHandler_(1 | 2 | 4, None)
        except Exception as e:
            renpy.log("ios_extras permissions: %r" % (e,))

    if ios_on:
        if not persistent._ios_permissions_done:
            persistent._ios_permissions_done = True
            persistent._mas_enable_notifications = True
        _ios_ask_permissions()
