"""Cut the Google Flow clips to the new voiceover. Every part the user kept in their
CapCut cut (assets/user_capcut_cut.mp4) is included; clips are only extended around it."""
import subprocess, os
HERE = os.path.dirname(os.path.abspath(__file__))
C = lambda n: os.path.join(HERE, "assets", "clips", n)
# (clip, src_start, duration, blur)     user's kept range in comments
SEGS = [
    ("01_angry.mp4",     4.92, 3.01, False),  # kept 4.92-7.93
    ("02_shocked.mp4",   0.00, 6.39, False),  # kept 1.58-4.48
    ("03_disbelief.mp4", 0.72, 6.50, False),  # kept 4.21-7.22
    ("04_bawo.mp4",      0.00, 7.90, False),  # kept 1.29-2.89 + 6.12-7.93
    ("05_detective.mp4", 3.75, 2.60, False),  # kept 3.75-6.27
    ("05_detective.mp4", 0.00, 4.40, True),   # blurred backdrop for the data-monitor evidence
    ("06a_sideeye.mp4",  0.00, 1.52, False),  # kept 0.00-1.52
    ("06b_sideeye.mp4",  2.17, 5.76, False),  # kept 2.17-7.93
    ("06a_sideeye.mp4",  1.52, 3.82, False),  # extension (looks at phone, team behind)
    ("07_tap.mp4",       1.00, 2.70, False),
    ("08_demand.mp4",    0.08, 2.52, False),  # kept 0.08-1.56
    ("08_demand.mp4",    6.12, 1.56, False),  # kept 6.12-7.68
    ("09_reflect.mp4",   0.04, 7.89, False),  # kept 0.04-7.93
]
if __name__ == "__main__":
    args = ["ffmpeg", "-y", "-loglevel", "error"]
    fc = []
    for i, (n, ss, d, blur) in enumerate(SEGS):
        args += ["-i", C(n)]
        f = (f"[{i}:v]fps=30,trim=start={ss}:duration={d},setpts=PTS-STARTPTS,"
             f"scale=1080:1920:flags=lanczos,setsar=1,eq=saturation=1.12:contrast=1.04,unsharp=5:5:0.6")
        if i == len(SEGS) - 1:  # hold her last frame under the end card so the video runs a full minute
            f += ",tpad=stop_mode=clone:stop_duration=2.3"
        if blur:
            f += ",gblur=sigma=28,eq=brightness=-0.12:saturation=1.3"
        fc.append(f + f"[v{i}]")
    fc.append("".join(f"[v{i}]" for i in range(len(SEGS))) + f"concat=n={len(SEGS)}:v=1:a=0[out]")
    os.makedirs(os.path.join(HERE, "build"), exist_ok=True)
    args += ["-filter_complex", ";".join(fc), "-map", "[out]", "-c:v", "libx264", "-crf", "14", "-preset", "fast",
             "-pix_fmt", "yuv420p", os.path.join(HERE, "build", "base.mp4")]
    subprocess.run(args, check=True)
    print("base ok", sum(s[2] for s in SEGS))
