"""Make an unsigned IPA from a prebuilt engine shell, on Linux, without Xcode.

Usage:
  python3 ci/fast/pack.py --shell love-11.5.zip --out Game.ipa --name "My Game" --bundle-id com.duckyisc00l.mygame \
      [--version 1.0] [--icon icon.png] [--put SRC=DEST ...] [--replace GLOB=SRC ...] [--rmtree DEST ...] [--set KEY=JSON ...]

--put SRC=DEST      copy a file or folder into the .app (DEST relative to the .app; folders replace what was there)
--replace GLOB=SRC  replace every file matching GLOB in the .app root with SRC, keeping its name (e.g. '*.pck=game.pck');
                    fails if nothing matches, so a changed shell layout is caught
--rmtree DEST       delete a path in the .app before --put
--set KEY=JSON      set an Info.plist key (value parsed as JSON when possible, else a string)

Shells are .app folders zipped by the fast-shell jobs and stored as assets of the engine-shells release.
"""
import argparse, fnmatch, json, os, plistlib, shutil, sys, tempfile, zipfile
from pathlib import Path

ICONS = {"AppIcon60x60@2x.png": 120, "AppIcon60x60@3x.png": 180, "AppIcon76x76~ipad.png": 76,
         "AppIcon76x76@2x~ipad.png": 152, "AppIcon83.5x83.5@2x~ipad.png": 167}


def safe_extract(zf, dest):
    dest = Path(dest).resolve()
    for m in zf.infolist():
        t = (dest / m.filename).resolve()
        if t != dest and not str(t).startswith(str(dest) + os.sep):
            sys.exit(f"unsafe path in zip: {m.filename}")
    zf.extractall(dest)
    for m in zf.infolist():   # keep executable bits (zipfile drops them)
        mode = (m.external_attr >> 16) & 0o777
        if mode and not m.is_dir():
            os.chmod(dest / m.filename, mode)


def inside(app, rel):
    p = (app / rel).resolve()
    if p != app.resolve() and not str(p).startswith(str(app.resolve()) + os.sep):
        sys.exit(f"path escapes the app: {rel}")
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shell", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--name", required=True)
    ap.add_argument("--bundle-id", required=True)
    ap.add_argument("--version", default="1.0")
    ap.add_argument("--icon", type=Path)
    ap.add_argument("--put", action="append", default=[])
    ap.add_argument("--merge", action="append", default=[], help="copy a folder's contents into the .app root")
    ap.add_argument("--replace", action="append", default=[])
    ap.add_argument("--rmtree", action="append", default=[])
    ap.add_argument("--set", action="append", default=[])
    a = ap.parse_args()

    with tempfile.TemporaryDirectory() as t:
        work = Path(t)
        with zipfile.ZipFile(a.shell) as z:
            safe_extract(z, work / "s")
        found = sorted((work / "s").rglob("*.app"), key=lambda p: len(p.parts))
        if not found:
            sys.exit("no .app in the shell zip")
        app = work / "Payload" / found[0].name
        app.parent.mkdir(parents=True)
        shutil.move(str(found[0]), app)

        for rel in a.rmtree:
            p = inside(app, rel)
            shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)
        for spec in a.replace:
            glob, src = spec.split("=", 1)
            hits = [p for p in app.iterdir() if fnmatch.fnmatch(p.name, glob)]
            if not hits:
                sys.exit(f"--replace {glob}: nothing in the shell matches")
            for h in hits:
                shutil.copyfile(src, h)
                print(f"- replaced {h.name} with {src}")
        for src in a.merge:
            shutil.copytree(src, app, dirs_exist_ok=True)
            print(f"- merged {src}/ into the app")
        for spec in a.put:
            src, dest = spec.split("=", 1)
            d = inside(app, dest)
            if Path(src).is_dir():
                shutil.rmtree(d, ignore_errors=True)
                shutil.copytree(src, d, symlinks=False)
            else:
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, d)
            print(f"- put {src} -> {dest}")

        ip = app / "Info.plist"
        info = plistlib.loads(ip.read_bytes())
        info.update({"CFBundleIdentifier": a.bundle_id, "CFBundleDisplayName": a.name, "CFBundleName": a.name[:15],
                     "CFBundleShortVersionString": a.version, "CFBundleVersion": a.version})
        for spec in a.set:
            k, v = spec.split("=", 1)
            try:
                info[k] = json.loads(v)
            except ValueError:
                info[k] = v
        if a.icon and a.icon.exists():
            from PIL import Image
            img = Image.open(a.icon).convert("RGBA")
            bg = Image.new("RGBA", img.size, (0, 0, 0, 255)); bg.alpha_composite(img)
            img = bg.convert("RGB")
            for n, px in ICONS.items():
                img.resize((px, px), Image.LANCZOS).save(app / n)
            # loose PNGs win only when no asset-catalogue icon is named
            info.pop("CFBundleIconName", None)
            info["CFBundleIcons"] = {"CFBundlePrimaryIcon": {"CFBundleIconFiles": ["AppIcon60x60"]}}
            info["CFBundleIcons~ipad"] = {"CFBundlePrimaryIcon": {"CFBundleIconFiles": ["AppIcon60x60", "AppIcon76x76", "AppIcon83.5x83.5"]}}
        ip.write_bytes(plistlib.dumps(info, fmt=plistlib.FMT_BINARY))
        shutil.rmtree(app / "_CodeSignature", ignore_errors=True)   # stale after changes; sideloaders re-sign
        (app / "embedded.mobileprovision").unlink(missing_ok=True)

        exe = app / info["CFBundleExecutable"]
        a.out.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for p in sorted((work / "Payload").rglob("*")):
                if p.is_dir() or p.is_symlink() and p.is_dir():
                    continue
                zi = zipfile.ZipInfo.from_file(p, p.relative_to(work).as_posix())
                mode = os.stat(p).st_mode & 0o777
                if p == exe or (p.parent.suffix == ".framework" and p.name == p.parent.stem):
                    mode |= 0o755
                zi.external_attr = (0o100000 | (mode or 0o644)) << 16
                zi.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(zi, p.read_bytes())
    print(f"- IPA: {a.out} ({a.out.stat().st_size / 1e6:.1f} MB), {a.bundle_id}")


if __name__ == "__main__":
    main()
