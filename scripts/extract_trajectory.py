#!/usr/bin/env python3

from pathlib import Path
import math
import rosbag2_py

from rclpy.serialization import deserialize_message
from nav_msgs.msg import Odometry

import sys
run = sys.argv[1] if len(sys.argv) > 1 else "MH03_run1"

bag_path = Path.home() / f"output/{run}"

output = (
    Path.home()
    / "vins-fusion-odometry-replication"
    / f"results/trajectories/{run}.txt"
)

output.parent.mkdir(parents=True, exist_ok=True)

reader = rosbag2_py.SequentialReader()

reader.open(
    rosbag2_py.StorageOptions(
        uri=str(bag_path),
        storage_id="mcap"
    ),
    rosbag2_py.ConverterOptions("cdr", "cdr")
)

poses = []
duplicates = 0
previous = None

while reader.has_next():

    topic, data, record_time = reader.read_next()

    if topic != "/odometry":
        continue

    msg = deserialize_message(data, Odometry)

    stamp = msg.header.stamp
    timestamp = stamp.sec * 10**9 + stamp.nanosec

    if timestamp == previous:
        duplicates += 1
        continue

    if previous is not None and timestamp < previous:
        raise ValueError("Out-of-order timestamps detected")

    previous = timestamp

    p = msg.pose.pose.position
    q = msg.pose.pose.orientation

    values = [p.x, p.y, p.z, q.x, q.y, q.z, q.w]

    if not all(math.isfinite(v) for v in values):
        raise ValueError("Invalid pose detected")

    poses.append((timestamp, values))

if not poses:
    raise RuntimeError("No odometry messages found")

with output.open("w") as file:
    for timestamp, values in poses:
        sec, ns = divmod(timestamp, 10**9)
        line = " ".join(f"{v:.10f}" for v in values)
        file.write(f"{sec}.{ns:09d} {line}\n")

print("Extraction successful!")
print("Unique poses:", len(poses))
print("Duplicate timestamps:", duplicates)
print("Start time:", poses[0][0] / 1e9)
print("End time:", poses[-1][0] / 1e9)
print("Duration:", (poses[-1][0] - poses[0][0]) / 1e9)
print("Saved to:", output)
