"""Resumable area renderer. All stages run only on request."""

import cv2, os, subprocess, sys, argparse, time, json, hashlib
from pathlib import Path

os.chdir(Path(__file__).resolve().parents[1])
p = argparse.ArgumentParser()
p.add_argument("area", choices=["A", "B", "C", "all"])
p.add_argument(
    "--profile", choices=["Preview", "Standard", "High", "Production"], default="High"
)
p.add_argument("--threads", type=int, default=2)
p.add_argument(
    "--force", default="", help="site, scene, detail, angle, overview or tiles"
)
args = p.parse_args()
profiles = {
    "Preview": (1024, 2, 768),
    "Standard": (2048, 4, 1024),
    "High": (4096, 3, 2048),
    "Production": (4096, 12, 2048),
}
sz, samples, ds = profiles[args.profile]
for k in "CAB" if args.area == "all" else args.area:
    out = Path(os.getenv("WORK", "work")) / k
    out.mkdir(parents=True, exist_ok=True)
    scene = out / (k + ".blend")
    blender = [
        "blender",
        "-t",
        str(args.threads),
        "-noaudio",
        "--python-exit-code",
        "1",
    ]

    def run(tag, cmd, result, inputs, **env):
        stamp = out / (tag + ".sha")
        digest = hashlib.sha256(str(env).encode())
        for path in inputs:
            digest.update(Path(path).read_bytes())
        if (
            result.exists()
            and stamp.exists()
            and stamp.read_text() == digest.hexdigest()
            and tag != args.force
        ):
            return
        stamp.unlink(missing_ok=True)
        t = time.monotonic()
        with open(out / (tag + ".log"), "w") as log:
            subprocess.run(
                cmd,
                env={**os.environ, **env},
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        assert result.exists()
        print(k, tag, round(time.monotonic() - t, 1), flush=True)
        stamp.write_text(digest.hexdigest())

    run(
        "site",
        [sys.executable, "living/site.py", k],
        out / "site.npz",
        [
            "living/site.py",
            "living/areas.json",
            os.getenv("HGT", "../../N52E021.hgt.gz"),
            *sorted(Path("assets").glob("*.jpg")),
        ],
    )
    if (out / "trees.npy").exists() and (out / "trees.npy").stat().st_mtime < (
        out / "site.npz"
    ).stat().st_mtime:
        (out / "trees.npy").unlink()
    subprocess.run([sys.executable, "living/validate.py", k], check=True)
    run(
        "scene",
        blender + ["-b", "-P", "living/scene.py", "--", k],
        scene,
        [
            "living/scene.py",
            out / "site.npz",
            out / "plan.json",
            out / "land.png",
            *sorted(Path("assets").glob("*.jpg")),
        ],
    )
    subprocess.run([sys.executable, "living/validate.py", k], check=True)
    for shot, size, count in [
        ("detail", ds, samples + int(args.profile == "High")),
        ("angle", 1200, 2),
        ("overview", sz, samples),
    ]:
        run(
            shot,
            blender + ["-b", str(scene), "-P", "living/render.py"],
            out / (shot + ".png"),
            [scene, "living/render.py"],
            SHOT=shot,
            SIZE=str(size),
            SAMPLES=str(count),
        )
    run(
        "tiles",
        [sys.executable, "living/tiles.py", k],
        Path("../public/landscape") / k / "mask.png",
        ["living/tiles.py", out / "detail.png", out / "overview.png"],
    )

    if k != "C":
        run(
            "presence",
            blender + ["-b", "-P", "living/objects.py", "--", k],
            out / "presence.png",
            ["living/objects.py"],
        )
        dst = Path("../server/overlays")
        dst.mkdir(parents=True, exist_ok=True)
        assert cv2.imwrite(
            str(dst / (k + ".webp")),
            cv2.imread(str(out / "presence.png"), -1),
            [cv2.IMWRITE_WEBP_QUALITY, 96],
        )
    if Path("../src").exists():
        subprocess.run([sys.executable, "living/index.py"], check=True)
