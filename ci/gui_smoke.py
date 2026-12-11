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


def about(root):
    """About: opens once (a second request raises the same window), shows the version, closes."""
    assert dc.logo_label(root, 52) is not None, "logo files missing (tools/assets)"
    a = dc.AboutDialog(root)
    pump(root, 5)
    assert dc.AboutDialog(root) is a, "About opened twice"
    assert dc.version_number() in a.info_text(), "version missing from About"
    a.destroy()
    pump(root, 3)


def launcher(mode):
    def build():
        dc.set_theme(mode)
        import main_launcher
        root = dc.make_window("DMSc Tools", (1060, 720))
        app = main_launcher.MainLauncher(root)
        pump(root)
        app.dark.set(not app.dark.get())
        app._toggle_theme()
        for scale, _ in dc.TEXT_SIZES:          # every text size, then back to the default
            app._set_size(scale)
            pump(root, 3)
        app._set_size(dc.DEFAULT_TEXT_SCALE)
        about(root)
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
        reads = getattr(app, "reads", None)
        if reads is not None and SAMPLE_DIR:     # Files per sample: each layout, then the sample list
            reads.path_field.var.set(SAMPLE_DIR)
            for layout in ("folder", "name", "file"):
                reads.layout.set(layout)
                reads.sub.set(layout != "folder")
                pump(root, 3)
            reads.layout.set("folder")
            dlg = dc.SamplesDialog(root, reads)
            pump(root, 5)
            dlg.rows[0][2].set("Renamed_01")
            dlg.ok()
            assert reads.selection.get(dlg.rows[0][0]) == "Renamed_01", "rename not kept"
            pump(root, 3)
        about(root)
        assert dc.VERSION not in root.title(), "version should be shown only in About"
        try:
            app.get_params()       # empty form: must raise ValueError, never crash
        except ValueError:
            pass
        return root
    return build


SAMPLE_DIR = ""


def make_sample_dir():
    """A small MinKNOW-like folder for the Files-per-sample controls."""
    import tempfile
    base = tempfile.mkdtemp(prefix="dmsc-gui-")
    for b in ("barcode01", "barcode02", "unclassified"):
        os.makedirs(os.path.join(base, b))
        for i in range(3):
            with open(os.path.join(base, b, f"FAX_{b}_{i}.fastq"), "w") as fh:
                fh.write("@r\nACGT\n+\nIIII\n")
    return base


def main():
    global SAMPLE_DIR
    SAMPLE_DIR = make_sample_dir()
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
