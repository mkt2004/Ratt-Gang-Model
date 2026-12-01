"""

PrefilterMotion.py - Initial program designed to scan through the raw footage and detect any sort of motion
        Outputs short clips of motion
        Super lightweight, is to be used to substantially decrease the workload of the machine learning model

Usage:
    python PrefilterMotion.py -i ./footage -o ./owl_candidates
    python PrefilterMotion.py --probe "footage/Ber2_Night2.mp4"
"""

import argparse, csv, hashlib, shutil, subprocess, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import cv2
import numpy as np
from tqdm import tqdm

import os

VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv"}

def scan_video(path, a):
    """ 
    Takes the path to a given video as well as set paramaters
    Returns a list of motion found in the video, and the duration of each clip
    a = [sample_every, width, pixel_thresh, min_frac, max_frac]
    """
    vid = cv2.VideoCapture(str(path), cv2.CAP_FFMPEG)
    if not vid.isOpened():
        raise RuntimeError("video failed to open")

    fps = vid.get(cv2.CAP_PROP_FPS) or 15.0
    skip = max(1, round(fps * a["sample_every"]))

    de_noise_kernel = np.ones((3, 3), np.uint8)
    hits, scores, prev, idx = [], [], None, 0

    """ takes every frame of the video and breaks once last frame is reached"""
    while vid.grab():
        """ only takes every nth frame defined by sample_every """
        if idx % skip == 0:
            ok, frame = vid.retrieve()
            if ok:
                h, w = frame.shape[:2]
                """ takes the given width and resizes the frame down to that scale """
                small = cv2.resize(frame, (a["width"], int(h * a["width"] / w)),
                                   interpolation=cv2.INTER_AREA)
                """ takes away all of the color (stored as BGR) and converts to grayscale """
                """ removes noise from a 5 x 5 window size around each pixel at a strength defined by OpenCV"""
                gray = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (5, 5), 0)

                """ the first frame will have nothing in previous """
                if prev is not None:
                    """ takes the difference between the pixels in the current frame and the previous frame """
                    """ it then checks if there is more of a change than the defined threshold """
                    mask = cv2.absdiff(gray, prev) > a["pixel_thresh"]
                    """ removes specks of noise defined by the dimensions of the kernel (3 x 3) and the strength defined by OpenCV """
                    mask = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_OPEN, de_noise_kernel)
                    """ takes the average of the 1s and 0s in the mask and gives what fraction of pixels have moved"""
                    frac = float(mask.mean())

                    scores.append(frac)
                    """ checks if the fraction of pixels that have moved is within the defined range """
                    if a["min_frac"] <= frac <= a["max_frac"]:
                        """ saves both the time and fraction of moved pixels within the range """
                        hits.append((idx / fps, frac))
                prev = gray
        idx += 1
    
    vid.release()
    return hits, idx / fps, scores

def build_windows(hits, duration, a):
    """
    Takes the hit list provided by scan_video and the duration of the video
    and returns the start and end time, number of hitsm and the score of the clip
    a = [min_hits, merge_gap, pre, post, max_clip]
    """
    """ Checks if the number of hits given falls under the set threshold """
    if len(hits) < a["min_hits"]:
        return []

    groups, cur = [], [hits[0]]
    """ Loops over the rest of the hits """
    for h in hits[1:]:
        """ 
        Checks if the difference between the hit's time and the current event 
        Is less then set defined gap
        """
        if h[0] - cur[-1][0] <= a["merge_gap"]:
            """ If it is it will append it to the same event """
            cur.append(h)
        else:
            """ If it isn't it will add the last event to groups and start up a new one"""
            groups.append(cur)
            cur = [h]
    """ The final event is added to the groups list """
    groups.append(cur)

    windows = []
    for g in groups:
        """
        Checks if there is a minimum number of hits in an event, if there isn't
        It is skipped
        """
        if len(g) < a["min_hits"]:
            continue

        """ Takes the time of the first hit and subtracts the pre time and defaulting to 0.0 if negative """
        start = max(0.0, g[0][0] - a["pre"])
        """ Takes the time of the last hit and adds the post time, defualts to clip duration of it goes past """
        end = min(duration, g[-1][0] + a["post"])
        """ Takes the highest motion value for the event """
        score = max(s for _, s in g)

        """ Current event's start time """
        t = start
        while t < end:
            """ Takes the start timestamp and adds the max clip duration to calculate the end """
            seg_end = min(t + a["max_clip"], end)
            """ Checks if the given duration is greater then 1 second, if not it is dropped """
            if seg_end - t >= 1.0:
                """ Adds all of information about the given clip to a list """
                windows.append((t, seg_end, len(g), score))
            """ Moves the time stamp forward for the start of the next clip """
            t = seg_end
    return windows

def cut_clip(src, dst, start, end):
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-ss", f"{start:.2f}",
        "-i", str(src),
        "-t", f"{end - start:.2f}",
        "-an",
        "-c:v", "libx264", "-preset", "veryfast", 
        "-crf", "23",
        str(dst),]

    subprocess.run(cmd, check=True)

def process_video(path_str, a):
    """ 
    Converts the path back to a Path because strings are 
    the safest thing to pass to worker processes
    """
    src = Path(path_str)

    try:
        hits, duration, _ = scan_video(src, a)
        """ Grabs the first 6 characters of a hash of the path to add to the file name """
        tag = hashlib.md5(path_str.encode()).hexdigest()[:6]

        rows = []
        """ Calls build_windows and immediatly loops through the outputted info """
        for start, end, n, score in build_windows(hits, duration, a):
            """ Provided output folder, created folder called candidates, filename in the format: videoname_6digitvalue_starttime"""
            dst = Path(a["output_dir"]) / "candidates" / f"{src.stem}_{tag}_{int(start):06d}s.mp4"
            """ the file get created, if failed, it gets caught by the except """
            cut_clip(src, dst, start, end)
            rows.append({
                "clip": dst.name, "source": path_str,
                "start_sec": round(start, 2), "end_sec": round(end, 2),
                "motion_hits": n, "max_motion": round(score, 4), 
            })
        """ Returning none means no error occured when created the video """
        return path_str, duration, rows, None

    except Exception as e:
        return path_str, 0.0, [], str(e)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input_dir", "-i", type=Path)
    p.add_argument("--output_dir", "-o", type=Path)
    p.add_argument("--probe", type=Path, help="scan ONE video, print score stats, cut nothing")
    p.add_argument("--sample-every", type=float, default=0.25)
    p.add_argument("--width", type=int, default=320)
    p.add_argument("--pixel-thresh", type=int, default=25)
    p.add_argument("--min-frac", type=float, default=0.05)
    p.add_argument("--max-frac", type=float, default=0.6)
    p.add_argument("--min-hits", type=int, default=2)
    p.add_argument("--merge-gap", type=float, default=5.0)
    p.add_argument("--pre", type=float, default=3.0)
    p.add_argument("--post", type=float, default=4.0)
    p.add_argument("--max-clip", type=float, default=12.0)
    p.add_argument("--workers", type=int, default=0)

    """ All of the defined arguments either manually set or default are parsed together into a """
    args = p.parse_args()
    a = vars(args)

    """ if --probe is given, it will scan a video and give scores for it without cutting video """
    if args.probe:
        hits, dur, scores = scan_video(args.probe, a)
        s = np.array(scores)
        if len(s) == 0:
            sys.exit("no frame comparisons made; video too short or unreadable")
        print(f"duration {dur:.0f}s, {len(s)} comparisons, {len(hits)} hits "
              f"({100 * len(hits) / max(1, len(s)):.1f}% of samples)")
        print("score percentiles 50/90/95/99/max:",
              [round(float(np.percentile(s, q)), 4) for q in (50, 90, 95, 99, 100)])
        print("events:", len(build_windows(hits, dur, a)))
        return

    """ Checks to see if the input and output directories were provided or if --probe was called """
    if not (args.input_dir and args.output_dir):
        sys.exit("need --input_dir and --output_dir (or --probe)")
    if shutil.which("ffmpeg") is None:
        sys.exit("ffmpeg not found on PATH")

    """ Creates the output directory """
    (args.output_dir / "candidates").mkdir(parents=True, exist_ok=True)
    manifest_path = args.output_dir / "manifest.csv"
    processed_path = args.output_dir / "processed.txt"
    """ Keeps track of the videos already processed """
    done = set(processed_path.read_text().splitlines()) if processed_path.exists() else set()
    videos = [str(v) for v in sorted(args.input_dir.rglob("*"))
              if v.is_file() and v.suffix.lower() in VIDEO_EXTS and str(v) not in done]
    print(f"{len(videos)} videos to scan ({len(done)} already done)")
    """ If all videos have already been processed it breaks out early """
    if not videos:
        return

    """ Assignes either the defined number of workers or one less then the CPU count """
    workers = args.workers or max(1, (os.cpu_count() or 2) - 1)
    fields = ["clip", "source", "start_sec", "end_sec", "motion_hits", "max_motion"]
    """ Checks if the manifest file exists """
    new = not manifest_path.exists()
    total = kept = 0.0
    n_clips = 0

    with open(manifest_path, "a", newline="") as mf, open(processed_path, "a") as pf, \
         ProcessPoolExecutor(max_workers=workers) as ex:
        w = csv.DictWriter(mf, fieldnames=fields)
        if new:
            w.writeheader()
        """ 
        Queues a video for a worker and returns a future as a placeholder for the reuslt 
        All videos are queued and workers pull from the queue
        
        """
        futs = [ex.submit(process_video, v, a) for v in videos]
        for fut in tqdm(as_completed(futs), total=len(futs), unit="video"):
            path_str, dur, rows, err = fut.result()
            if err:
                tqdm.write(f"FAILED {path_str}: {err}")
                continue
            w.writerows(rows)
            pf.write(path_str + "\n")
            mf.flush(); pf.flush()
            total += dur
            n_clips += len(rows)
            kept += sum(r["end_sec"] - r["start_sec"] for r in rows)

    print(f"\nScanned {total / 3600:.2f} h, kept {n_clips} clips ({kept / 60:.1f} min)"
          f" = {100 * kept / max(1, total):.1f}% of footage")

if __name__ == "__main__":
    main()