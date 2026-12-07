"""
Open every DMSc Tools window for real (CustomTkinter), exercise the controls, then close it.

  python ci/gui_smoke.py [--app <folder with main_launcher.py and tools/>] [--shots <folder>]

Needs a display (on Linux CI run it under xvfb-run). Exits 1 if any window fails to build.
With --shots, saves a screenshot of each window when Pillow can grab the screen.
"""
import argparse
import importlib
import os
import sys
import traceback

ap = argparse.ArgumentParser()
ap.add_argument("--app", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ap.add_argument("--shots", default="")
args = ap.parse_args()
APP = os.path.abspath(args.app)
sys.path[:0] = [os.path.join(APP, "tools"), APP]

import dmsc_common as dc  # noqa: E402


def shot(root, name):
    if not args.shots:
        return
    try:
        from PIL import ImageGrab
        os.makedirs(args.shots, exist_ok=True)
        root.update()
        x, y = root.winfo_rootx(), root.winfo_rooty()
        ImageGrab.grab((x, y, x + root.winfo_width(), y + root.winfo_height())).save(
            os.path.join(args.shots, f"{name}.png"))
    except Exception as e:
        print(f"   (no screenshot: {e})")


def pump(root, n=20):
    for _ in range(n):
        root.update_idletasks()
        root.update()


def check(name, build):
    try:
        root = build()
        pump(root)
        shot(root, name)
        root.destroy()
        print(f"PASS  {name}", flush=True)
        return True
    except Exception:
        print(f"FAIL  {name}\n{traceback.format_exc()}", flush=True)
        return False


def launcher(mode):
    def build():
        dc.set_theme(mode)
        import main_launcher
        root = dc.make_window("DMSc Tools", (1060, 720))
        app = main_launcher.MainLauncher(root)
        pump(root)
        app.dark.set(not app.dark.get())
        app._toggle_theme()
        return root
    return build


def tool(module, cls, actions=()):
    def build():
        m = importlib.import_module(module)
        root = dc.make_window("t", getattr(m, cls).SIZE)
        app = getattr(m, cls)(root)
        app.set_progress(2, 5, "Testing")
        app.console.write("header line", "header")
        app.console.write("$ command", "cmd")
        app.console.write("ok", "success")
        for a in actions:
            a(app)
            pump(root, 3)
        try:
            app.get_params()       # empty form: must raise ValueError, never crash
        except ValueError:
            pass
        return root
    return build


def main():
    os.environ.setdefault("DMSC_THEME", "light")
    results = [
        check("launcher-light", launcher("light")),
        check("launcher-dark", launcher("dark")),
        check("qc", tool("qc", "QCApp", [lambda a: a.mode.set("trim"), lambda a: a.platform.set("illumina")])),
        check("map-nanopore", tool("map_nanopore_gui", "NanoporeMapApp")),
        check("map-illumina-se", tool("map_illumina_single", "IlluminaSingleApp")),
        check("map-illumina-pe", tool("map_illumina_pair", "IlluminaPairedApp")),
        check("align", tool("Align_gui", "AlignApp",
                            [lambda a: a.mode.set(m) for m in ("align", "consensus", "both")])),
    ]
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
