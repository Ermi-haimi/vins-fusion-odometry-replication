"""Estimate pinhole intrinsics from a landscape OpenCamera Sensors video."""
import argparse
import json
from pathlib import Path
import cv2 as cv
import numpy as np

p = argparse.ArgumentParser()
p.add_argument("video")
p.add_argument("--square-mm", type=float, default=24)
p.add_argument("--out", type=Path, default=Path("results/calibration"))
a = p.parse_args()
cap = cv.VideoCapture(a.video)
if not cap.isOpened():
    raise SystemExit("Cannot open video. Check path and HEVC support.")
step = max(1, round(cap.get(cv.CAP_PROP_FPS) / 3))
points, frames = [], []
i = 0
while cap.grab():
    i += 1
    if (i-1) % step:
        continue
    ok, frame = cap.retrieve()
    if not ok:
        continue
    gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
    size = gray.shape[::-1]
    if size != (1280, 720):
        raise SystemExit(f"Expected landscape 1280x720, decoded {size}. Check rotation and recording settings.")
    ok, corners = cv.findChessboardCorners(gray, (9,6),
        cv.CALIB_CB_ADAPTIVE_THRESH | cv.CALIB_CB_NORMALIZE_IMAGE | cv.CALIB_CB_FAST_CHECK)
    if not ok:
        continue
    corners = np.asarray(corners, dtype=np.float32).reshape(-1, 1, 2)
    cv.cornerSubPix(gray, corners, (5,5), (-1,-1),
                    (cv.TERM_CRITERIA_EPS | cv.TERM_CRITERIA_MAX_ITER, 40, 0.001))
    if any(np.mean(np.linalg.norm(corners-c, axis=2)) < 20 for c in points):
        continue
    points.append(corners)
    frames.append(i-1)
cap.release()
print("Frames scanned:", i, "Distinct detections:", len(points))
if len(points) < 12:
    raise SystemExit("Too few views. Keep all squares visible and pause at more angles.")
obj = np.zeros((54,3), np.float32)
obj[:,:2] = np.mgrid[0:9,0:6].T.reshape(-1,2) * a.square_mm
rms,K,D,R,T = cv.calibrateCamera([obj]*len(points),points,size,None,None,flags=cv.CALIB_FIX_K3)
errors = []
for c,r,t in zip(points,R,T):
    pred = cv.projectPoints(obj,r,t,K,D)[0]
    errors.append(float(np.sqrt(np.mean(np.sum((pred-c)**2, axis=2)))))
fx,fy,cx,cy = map(float,(K[0,0], K[1,1], K[0,2], K[1,2]))
k1,k2,p1,p2 = D.ravel()[:4].tolist()
info = dict(resolution=size, square_mm=a.square_mm, views=len(points), rms_px=rms,
            fx=fx,fy=fy,cx=cx,cy=cy,k1=k1,k2=k2,p1=p1,p2=p2,k3=0)
print(json.dumps(info,indent=2))
info["frame_rms_px"] = dict(zip(frames,errors))
a.out.mkdir(parents=True,exist_ok=True)
(a.out/"calibration.json").write_text(json.dumps(info,indent=2))
(a.out/"s23_pinhole.yaml").write_text(f"""%YAML:1.0
---
model_type: PINHOLE
camera_name: cam0
image_width: 1280
image_height: 720
distortion_parameters:
   k1: {k1}
   k2: {k2}
   p1: {p1}
   p2: {p2}
projection_parameters:
   fx: {fx}
   fy: {fy}
   cx: {cx}
   cy: {cy}
""")
print("Saved to", a.out)
