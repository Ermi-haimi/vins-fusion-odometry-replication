#!/usr/bin/env python3
import subprocess as sp
import time
import signal
from pathlib import Path

home = Path.home()
repo = home / "vins-fusion-odometry-replication"
bag = home / "datasets/euroc/MH03_stereo_full"
output = home / "output/MH03_run6"
config = (home / "vins_fusion_ws/src/vins_fusion_ros2"
          / "config/euroc/euroc_stereo_imu_config.yaml")

log = home / "output/logs/MH03_run6.log"
log.parent.mkdir(parents=True, exist_ok=True)

assert config.exists() and bag.exists()
assert not output.exists(), "Run 6 already exists"

processes = []

def stop(p):
    if p.poll() is None:
        p.send_signal(signal.SIGINT)
        try:
            p.wait(timeout=15)
        except sp.TimeoutExpired:
            p.terminate()
            p.wait(timeout=10)

with log.open("w") as f:
    try:
        print("Starting stereo VINS-Fusion...", flush=True)

        prefix = sp.check_output(
            ["ros2","pkg","prefix","vins_fusion_ros2"],
            text=True
        ).strip()

        executable = (Path(prefix) / "lib/vins_fusion_ros2"
                      / "vins_fusion_ros2_node")

        node = sp.Popen([
            str(executable),
            "--ros-args",
            "-p", "use_sim_time:=true",
            "-p", f"config_file:={config}"
        ], stdout=f, stderr=sp.STDOUT)

        processes.append(node)
        time.sleep(4)

        if node.poll() is not None:
            raise RuntimeError(f"Estimator failed. Check {log}")

        print("Starting recorder...", flush=True)

        recorder = sp.Popen([
            "ros2","bag","record","/odometry",
            "-o",str(output)
        ], stdout=f, stderr=sp.STDOUT)

        processes.append(recorder)
        time.sleep(4)

        if recorder.poll() is not None:
            raise RuntimeError(f"Recorder failed. Check {log}")

        print("Playing 135 seconds at 0.2x...", flush=True)

        sp.run([
            "ros2","bag","play",str(bag),
            "--clock","100","--rate","0.2"
        ], check=True)

        time.sleep(5)

    finally:
        for p in reversed(processes):
            stop(p)

print("Extracting trajectory...", flush=True)

sp.run([
    "python3", "scripts/extract_trajectory.py",
    "MH03_run6"
], cwd=repo, check=True)

import numpy as np

data = np.atleast_2d(np.loadtxt(
    repo / "results/trajectories/MH03_run6.txt"
))

t = data[:,0] - data[0,0]
d = np.linalg.norm(data[:,1:4]-data[0,1:4], axis=1)

print("\n===== RUN 6 RESULTS =====")

for sec in range(0,int(t[-1])+1,5):
    i = np.argmin(abs(t-sec))
    print(f"{t[i]:6.2f}s : {d[i]:10.3f} m")

print("Maximum displacement:",round(d.max(),3),"m")
print("Duration:",round(t[-1],3),"s")
