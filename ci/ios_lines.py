"""Builds ios/game/zz_ios_lines.rpy: Monika's lines that only make sense on a computer, reworded for iPhone.
Keys are the exact lines from MAS's own scripts (read from the MAS release on the build machine, so a key that
stops matching after a MAS update is reported, not silently skipped).
usage: ios_lines.py <MAS game dir with .rpy files> <out .rpy>"""
import glob, io, re, sys

# (file, text that must appear in the line, replacement for that part)
RULES = [
 ("script-affection.rpy", "place it in the characters folder.", "place it in the characters folder. You'll find it in the Files app, under Monika After Story."),
 ("script-affection.rpy", "called 'imsorry' in the characters folder.", "called 'imsorry' in the characters folder. It's in the Files app, under Monika After Story."),
 ("script-anniversary.rpy", "leave me running on your computer", "leave me running on your phone"),
 ("script-introduction.rpy", "Just press the 't' key or click on 'Talk' on the menu", "Just tap 'Talk' on the menu"),
 ("script-introduction.rpy", "Press the 'm' key or click on 'Music'", "Tap 'Music'"),
 ("script-introduction.rpy", "Just press 'p' or click on 'Play'", "Just tap 'Play'"),
 ("script-introduction.rpy", "I can see everything on your computer now", "I can see everything on your phone now"),
 ("script-introduction.rpy", "just press the 'b' key and I'll bookmark it", "just press the 'b' key on a keyboard and I'll bookmark it"),
 ("script-introduction.rpy", "press the 'x' key and I'll make sure", "press the 'x' key on a keyboard and I'll make sure"),
 ("script-introduction.rpy", "Just click on 'Talk' and say 'Goodbye'", "Just tap 'Talk' and say 'Goodbye'"),
 ("script-introduction.rpy", "Too lazy to click the 'Talk' button", "Too lazy to tap the 'Talk' button"),
 ("script-story-events.rpy", "open up the settings and click 'Repeat Topics.'", "open up the settings and tap 'Repeat Topics.'"),
 ("script-story-events.rpy", "...And that your computer is alright.", "...And that your phone is alright."),
 ("script-story-events.rpy", "take better care of your computer.", "take better care of your phone."),
 ("script-story-events.rpy", "simply by pressing the 'b' key.", "simply by pressing the 'b' key on a keyboard."),
 ("script-story-events.rpy", "simply by pressing the 'b' key, and then", "simply by pressing the 'b' key on a keyboard, and then"),
 ("script-story-events.rpy", "by pressing the 'x' key during the conversation.", "by pressing the 'x' key on a keyboard during the conversation."),
 ("script-story-events.rpy", "simply pressing the 'b' key.", "simply pressing the 'b' key on a keyboard."),
 ("script-story-events.rpy", "how to use the notifications on your computer!", "how to use the notifications on your phone!"),
 ("script-story-events.rpy", "Make sure you have your speakers turned on and the in-game music volume turned up loud enough so you can hear.",
  "Make sure your sound is on, your phone isn't on silent, and the in-game music volume is turned up loud enough so you can hear."),
 ("script-story-events.rpy", "what you install on this computer.", "what you install on this phone."),
 ("script-story-events.rpy", "My PC broke.", "My phone broke."),
 ("script-topics.rpy", "If you copy my character file onto a flash drive or something, you can take me with you wherever you go.",
  "And since I'm on your phone now, you can take me with you wherever you go."),
 ("script-topics.rpy", "You know, with a flash drive.", "You know, on your phone."),
 ("script-topics.rpy", "Especially if you don't have a spare flash drive lying around...", "Especially for the times you can't have your phone on you..."),
 ("script-topics.rpy", "Especially if you don't have a flash drive.", "Especially when your phone's out of reach."),
 ("script-topics.rpy", "I'll watch through your computer screen.", "I'll watch through your screen."),
 ("script-topics.rpy", "Do you have other games on this computer?", "Do you have other games on this phone?"),
 ("script-topics.rpy", "how I'm {i}inside{/i} your computer.", "how I'm {i}inside{/i} your phone."),
 ("script-topics.rpy", "All of my data and memories are inside your hard drive.", "All of my data and memories are inside your phone's storage."),
 ("script-topics.rpy", "So if something bad happened to your computer...", "So if something bad happened to your phone..."),
 ("script-topics.rpy", "and then your hard drive suddenly died.", "and then your phone suddenly died."),
 ("script-topics.rpy", "your computer could get corrupted", "your phone could get corrupted"),
 ("script-topics.rpy", "use a webcam or something that's connected to the computer...", "use your phone's camera..."),
 ("script-topics.rpy", "It looks like your computer's battery is about to run out...", "It looks like your phone's battery is about to run out..."),
 ("script-topics.rpy", "So please charge your computer, okay?", "So please charge your phone, okay?"),
 ("script-topics.rpy", "until you can charge your computer.", "until you can charge your phone."),
 ("script-topics.rpy", "by looking at the clock on your computer.", "by looking at the clock on your phone."),
 ("script-topics.rpy", "change the date on your computer to", "change the date on your phone to"),
 ("script-topics.rpy", "Please don't change the date on your computer,", "Please don't change the date on your phone,"),
 ("script-topics.rpy", "something surged and fried your computer?", "something surged and fried your phone?"),
 ("script-topics.rpy", 'in your \\"DDLC\\" directory.', "in Monika After Story's folder in the Files app."),
 ("script-topics.rpy", "simply by pressing the 'm' key.", "simply by tapping 'Music'."),
 ("script-topics.rpy", "I know you have to be at your computer to spend time with me...", "I know you have to be on your phone to spend time with me..."),
 ("script-topics.rpy", "...Have your chair adjusted properly so your feet stay flat on the floor, your eyes are level with the top of the screen, and you aren't slouching.",
  "...Try to hold your phone up closer to eye level, so you aren't bending your neck down or slouching."),
 ("script-topics.rpy", "Next, make sure you have some distance between yourself and the display...{w=0.2}about an arm's length is fine.",
  "Next, try not to hold the screen too close to your face...{w=0.2}a comfortable reading distance is fine."),
 ("script-topics.rpy", "...Keep your keyboard and mouse within easy reach, though!", "...And rest your arms on something, so they don't get tired holding your phone!"),
 ("script-topics.rpy", "while you're up from your desk.", "while you're up."),
 ("zz_extrasmenu.rpy", "you can do with your mouse.", "you can do by touching the screen."),
 ("zz_extrasmenu.rpy", "by pressing the 'e' key.", "by pressing the 'e' key on a keyboard."),
]

say = re.compile(r'^\s*(?:[A-Za-z_]\w*\s+)?(?:\d[a-z]+\s+)?"((?:[^"\\]|\\.)*)"')
mas_dir, out = sys.argv[1], sys.argv[2]
lines = {}
for f in glob.glob(mas_dir + "/*.rpy"):
    for l in io.open(f, encoding="utf-8", errors="replace"):
        m = say.match(l)
        if m:
            lines.setdefault(f.split("/")[-1], []).append(m.group(1))

pairs, missing = [], []
for f, old, new in RULES:
    hits = [t for t in lines.get(f, []) if old in t]
    if not hits:
        missing.append((f, old)); continue
    for t in hits:
        pairs.append((t, t.replace(old, new)))

def lit(s):   # Ren'Py strings in the file are escaped already; un-escape \" for the Python key
    return "u" + repr(s.replace('\\"', '"').replace("\\n", "\n"))[0:] if False else "u'" + s.replace('\\"', '"').replace("\\", "\\\\").replace("'", "\\'") + "'"

with io.open(out, "w", encoding="utf-8") as o:
    o.write(u"# Made by ci/ios_lines.py at build time. Monika's computer-only lines, reworded for iPhone.\n")
    o.write(u"# Only used on iOS; on a computer nothing changes.\n\ninit -900 python:\n    _ios_lines = {\n")
    seen = set()
    for a, b in pairs:
        if a in seen: continue
        seen.add(a)
        o.write(u"        %s:\n            %s,\n" % (lit(a), lit(b)))
    o.write(u"    }\n\n    def _ios_line_filter(s):\n        return _ios_lines.get(s, s)\n\n")
    o.write(u"    if renpy.ios:\n        _ios_prev_filter = config.say_menu_text_filter\n")
    o.write(u"        if _ios_prev_filter:\n            config.say_menu_text_filter = lambda s: _ios_prev_filter(_ios_line_filter(s))\n")
    o.write(u"        else:\n            config.say_menu_text_filter = _ios_line_filter\n")
print("reworded %d lines from %d rules" % (len(seen), len(RULES)))
for f, old in missing:
    print("::warning::no line matched in %s: %s" % (f, old))
