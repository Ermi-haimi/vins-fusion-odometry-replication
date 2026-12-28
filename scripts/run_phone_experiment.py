#!/usr/bin/env python3
"""Create phone config, replay converted bag, record and extract odometry."""
import argparse
import math
import re
import shutil
import signal
import subprocess as sp
import time
from pathlib import Path
import numpy as np

p = argparse.ArgumentParser()
p.add_argument("bag",type=Path)
p.add_argument("calibration",type=Path,help="s23_pinhole.yaml")
p.add_argument("--run",default="S23_walk1")
p.add_argument("--rate",type=float,default=0.2)
p.add_argument("--port-side",choices=["right","left"],default="right")
p.add_argument("--fixed-extrinsics", action="store_true")
a = p.parse_args()
if not a.run.isidentifier() or a.rate <= 0:
    p.error("Invalid run name or rate")
home = Path.home()
repo = home/"vins-fusion-odometry-replication"
src = home/"vins_fusion_ws/src/vins_fusion_ros2/config/euroc/euroc_mono_imu_config.yaml"
cfgdir = repo/"configs"/a.run
out = home/"output"/a.run
log = home/"output/logs"/f"{a.run}.log"
if out.exists() or cfgdir.exists():
    raise SystemExit("Run already exists. Choose another --run.")
if not a.bag.is_dir() or not a.calibration.is_file():
    raise SystemExit("Missing converted bag or intrinsic calibration")
cfgdir.mkdir(parents=True)
shutil.copy2(a.calibration,cfgdir/"s23_pinhole.yaml")
cfg = src.read_text()
def put(key,value):
    global cfg
    cfg,n = re.subn(r"(?m)^"+re.escape(key)+r"\s*:.*$",f"{key}: {value}",cfg)
    if n!=1:
        raise ValueError(f"Missing/duplicate config key: {key}")
for key,value in {"cam0_calib":'"s23_pinhole.yaml"',"image_width":1280,
                  "image_height":720,"estimate_extrinsic":0 if a.fixed_extrinsics else 1,"show_track":0,
                  "save_image":0,"output_path":f'"{out.parent}/"',"estimate_td":0}.items():
    put(key,value)
# Android portrait axes: x right, y toward phone top, z out of screen.
# Landscape port-right rear camera optical axes: x=-y, y=-x, z=-z.
# Zero translation is an initial guess, not a measured extrinsic calibration.
q = -1 if a.port_side=="right" else 1
matrix = f"[0, {q}, 0, 0, {q}, 0, 0, 0, 0, 0, -1, 0, 0, 0, 0, 1]"
cfg,n = re.subn(r"(?ms)(^body_T_cam0:.*?^\s*data:\s*)\[.*?\]",lambda m:m.group(1)+matrix,cfg,count=1)
if n!=1:
    raise ValueError("Missing extrinsic matrix")
config = cfgdir/"phone_mono_imu.yaml"
config.write_text(cfg)
log.parent.mkdir(parents=True,exist_ok=True)
prefix = Path(sp.check_output(["ros2","pkg","prefix","vins_fusion_ros2"],text=True).strip())
executable = prefix/"lib/vins_fusion_ros2/vins_fusion_ros2_node"
def stop(proc):
    if proc.poll() is None:
        proc.send_signal(signal.SIGINT)
        try:
            proc.wait(timeout=20)
        except sp.TimeoutExpired:
            proc.terminate()
            proc.wait(timeout=10)
with log.open("w") as f:
    processes=[]
    try:
        print("Starting estimator:",config,flush=True)
        node=sp.Popen([str(executable),"--ros-args","-r","__node:=vins_fusion_ros2_node",
                       "-p","use_sim_time:=true","-p",f"config_file:={config}"],stdout=f,stderr=sp.STDOUT)
        processes.append(node)
        time.sleep(4)
        if node.poll() is not None:
            raise RuntimeError(f"Estimator startup failed; see {log}")
        rec=sp.Popen(["ros2","bag","record","-s","mcap","-o",str(out),"/odometry"],stdout=f,stderr=sp.STDOUT)
        processes.append(rec)
        time.sleep(4)
        if rec.poll() is not None:
            raise RuntimeError("Recorder failed")
        print("Playing bag at",a.rate,flush=True)
        player=sp.Popen(["ros2","bag","play",str(a.bag),"--clock","100","--rate",str(a.rate)])
        processes.append(player)
        while player.poll() is None:
            if node.poll() is not None:
                raise RuntimeError("Estimator exited during playback")
            time.sleep(1)
        if player.returncode:
            raise RuntimeError("Playback failed")
        time.sleep(4)
    finally:
        for proc in reversed(processes):
            stop(proc)
sp.run(["python3",str(repo/"scripts/extract_trajectory.py"),a.run],cwd=repo,check=True)
data=np.atleast_2d(np.loadtxt(repo/"results/trajectories"/f"{a.run}.txt"))
pos=data[:,1:4]
d=np.linalg.norm(pos-pos[0],axis=1)
print("Poses:",len(data))
print("Duration (s):",data[-1,0]-data[0,0])
print("Maximum displacement (m):",d.max())
print("Endpoint displacement (m):",d[-1])
print("Log:",log)
