"""Run the real extension + real backend (Haiku) on a live page and save screenshots for the docs.

Usage:  uv run python scripts/demo_extension.py https://en.wikipedia.org/wiki/Great_Wall_of_China --verdicts 3
        ... --gif docs/images/extension-demo.gif --speed 4     # also record the session as an animated GIF
Global context: this is the "run it like a user" check for the browser path. It spends real
(API-equivalent) budget through the normal app ledger purposes (app-extract / app-verify).
Sources: Playwright video recording (record_video_dir; the file is written when the context closes),
https://playwright.dev/python/docs/videos ; ffmpeg two-pass GIF palette (palettegen / paletteuse),
https://ffmpeg.org/ffmpeg-filters.html#palettegen-1 and https://ffmpeg.org/ffmpeg-filters.html#paletteuse
"""

from __future__ import annotations

import argparse
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from factcheck.backend import Backend
from factcheck.config import load_settings
from factcheck.log import setup_logging

ROOT = Path(__file__).resolve().parents[1]


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def webm_to_gif(webm: Path, gif: Path, speed: float, width: int = 720, fps: int = 5) -> None:
    """Speed up (setpts), drop to `fps`, scale, then build one 256-colour palette for the whole clip and apply it."""
    vf = (f"setpts=PTS/{speed},fps={fps},scale={width}:-1:flags=lanczos,"
          "split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4")
    subprocess.run([shutil.which("ffmpeg"), "-y", "-loglevel", "error", "-i", str(webm), "-vf", vf, "-loop", "0", str(gif)],
                   check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--verdicts", type=int, default=3, help="stop after this many verdicts")
    ap.add_argument("--out", default=str(ROOT / "docs" / "images" / "extension-demo.png"))
    ap.add_argument("--timeout", type=float, default=420)
    ap.add_argument("--gif", default=None, help="also record the session and write it as an animated GIF here")
    ap.add_argument("--speed", type=float, default=1.0, help="GIF playback speed-up (say so in any caption)")
    args = ap.parse_args()
    if args.gif and shutil.which("ffmpeg") is None:
        sys.exit("--gif needs ffmpeg on PATH (https://ffmpeg.org/download.html)")
    video_dir = Path(tempfile.mkdtemp()) if args.gif else None

    settings = load_settings()
    setup_logging(settings.logs_dir, name="demo-extension")
    backend = Backend(settings, port=free_port())
    if args.gif:
        backend.service.cache = None          # a recording must show live verification, not instant cache hits
    verdicts: list[dict] = []
    backend.service.listeners.append(lambda e: verdicts.append(e) if e["type"] == "verdict" else None)
    backend.start()
    with sync_playwright() as p:
        video = {"record_video_dir": str(video_dir), "record_video_size": {"width": 1280, "height": 900}} if video_dir else {}
        ctx = p.chromium.launch_persistent_context(
            tempfile.mkdtemp(), channel="chromium", headless=True, viewport={"width": 1280, "height": 900},
            args=[f"--disable-extensions-except={ROOT / 'extension'}", f"--load-extension={ROOT / 'extension'}"], **video)
        worker = ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event("serviceworker")
        # wait for the extension's one-time settings migration (onInstalled), or it can overwrite what is set here
        worker.evaluate("""async () => { for (let i = 0; i < 100; i++) {
            if ((await chrome.storage.local.get('settingsVersion')).settingsVersion === 2) return;
            await new Promise((r) => setTimeout(r, 50)); } }""")
        worker.evaluate("s => chrome.storage.local.set(s)", {"token": settings.server_token,
                                                              "serverUrl": f"ws://127.0.0.1:{backend.port}/ws"})
        page = ctx.new_page()
        page.goto(args.url, wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        # what Alt+Shift+F does: the service worker asks the active tab to check the visible page (the default,
        # on-request mode). By active tab, as the command does: without the "tabs" permission the worker cannot
        # see other sites' URLs, so a query by URL finds nothing.
        page.bring_to_front()
        worker.evaluate("""async () => { const [tab] = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
                                         await askTab(tab.id, { type: "checkPage" }); }""")
        start = time.time()
        while len(verdicts) < args.verdicts and time.time() - start < args.timeout:
            time.sleep(1)
        page.wait_for_timeout(800)
        print(f"{len(verdicts)} verdicts in {time.time() - start:.0f}s")
        for e in verdicts:
            v = e["verdict"]
            print(f"- {v.label} {v.confidence:.2f} | {v.claim} | flags={v.flags} | ${v.cost_usd:.4f}")
        # hover the first verdict's highlighted text to open the card, then screenshot. The point comes from the
        # highlight range's own rectangles (content.js opens the card when the caret position under the mouse is
        # inside a claim range); a rectangle of the whole text node could start before the claim. The point must
        # be on plain text, not a link: hovering a link also opens the site's own link preview.
        rect = page.evaluate("""() => {
            for (const k of ['fc-refuted','fc-conflicting','fc-supported','fc-nee']) {
              for (const range of CSS.highlights.get(k) || []) {
                const first = range.getClientRects()[0]; if (!first) continue;
                window.scrollBy(0, first.top - 200);
                for (const r of range.getClientRects()) {
                  if (r.width < 12) continue;
                  const x = r.left + Math.min(20, r.width / 2), y = r.top + r.height / 2;
                  const el = document.elementFromPoint(x, y);
                  if (el && !el.closest('a')) return {x, y};
                }
              }
            } return null; }""")
        if rect:
            page.mouse.move(rect["x"], rect["y"])
            page.wait_for_timeout(700)
        page.screenshot(path=args.out)
        print("screenshot:", args.out)
        if video_dir:
            page.wait_for_timeout(int(3000 * args.speed))         # let the GIF end on the open card for ~3 s
        ctx.close()                                                # writes the video file
        if video_dir:
            webm_to_gif(Path(page.video.path()), Path(args.gif), args.speed)
            print(f"gif: {args.gif} ({Path(args.gif).stat().st_size / 1e6:.1f} MB, sped up {args.speed:g}x)")
    backend.stop()
    print(f"ledger total: ${backend.ledger.spent_total():.4f}")


if __name__ == "__main__":
    main()
