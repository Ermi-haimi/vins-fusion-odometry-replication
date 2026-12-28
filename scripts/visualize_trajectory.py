#!/usr/bin/env python3

import time
import sys
import rclpy
import numpy as np

from pathlib import Path
from nav_msgs.msg import Path as ROSPath
from geometry_msgs.msg import PoseStamped

from rclpy.qos import (
    QoSProfile,
    DurabilityPolicy,
    ReliabilityPolicy
)

run = sys.argv[1] if len(sys.argv) > 1 else "MH03_run6"
file = (
    Path(__file__).resolve().parents[1]
    / f"results/trajectories/{run}.txt"
)

data = np.loadtxt(file)

rclpy.init()
node = rclpy.create_node("vins_trajectory_replay")

qos = QoSProfile(
    depth=1,
    reliability=ReliabilityPolicy.RELIABLE,
    durability=DurabilityPolicy.TRANSIENT_LOCAL
)

publisher = node.create_publisher(
    ROSPath, "/vins_trajectory", qos
)

path = ROSPath()
path.header.frame_id = "world"

poses = []

for row in data:
    pose = PoseStamped()
    pose.header.frame_id = "world"

    pose.pose.position.x = float(row[1])
    pose.pose.position.y = float(row[2])
    pose.pose.position.z = float(row[3])

    pose.pose.orientation.x = float(row[4])
    pose.pose.orientation.y = float(row[5])
    pose.pose.orientation.z = float(row[6])
    pose.pose.orientation.w = float(row[7])

    poses.append(pose)

def publish():
    path.header.stamp = node.get_clock().now().to_msg()
    publisher.publish(path)
    rclpy.spin_once(node, timeout_sec=0.001)

print(f"VINS-Fusion | recorded trajectory: {run}")
print("Recorded poses:", len(poses))
print("Waiting for RViz Path display...")

while rclpy.ok() and publisher.get_subscription_count() == 0:
    rclpy.spin_once(node, timeout_sec=0.2)

path.poses = poses.copy()
publish()

print("Full trajectory preview published.")

try:
    while rclpy.ok():
        input("\nPress ENTER to start trajectory replay...")

        path.poses = []
        publish()

        print("Replay starts in 5 seconds...")
        time.sleep(5)

        start = time.monotonic()
        duration = 40.0
        index = 0

        while index < len(poses):
            progress = min(
                (time.monotonic() - start) / duration,
                1.0
            )

            target = data[0,0] + progress * (
                data[-1,0] - data[0,0]
            )

            while index < len(poses) and (
                data[index,0] <= target or progress >= 1.0
            ):
                path.poses.append(poses[index])
                index += 1

            publish()
            time.sleep(0.05)

        print("Replay complete. Full trajectory displayed.")

except (KeyboardInterrupt, EOFError):
    pass

finally:
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()
