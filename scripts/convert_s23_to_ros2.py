#!/usr/bin/env python3
"""Convert a single OpenCamera Sensors recording ZIP to a ROS 2 bag.

Preserves measured frame timestamps and interpolates acceleration to gyro times.
Phone sensor axes are preserved; the estimator config handles camera extrinsics.
"""
import argparse
import csv
import heapq
import shutil
import tempfile
import zipfile
from pathlib import Path

import cv2
import numpy as np
import rosbag2_py
from cv_bridge import CvBridge
from rclpy.serialization import serialize_message
from sensor_msgs.msg import Imu

p = argparse.ArgumentParser()
p.add_argument("recording", type=Path, help="Original OpenCamera ZIP")
p.add_argument("output", type=Path, help="New ROS 2 bag directory")
a = p.parse_args()
if a.output.exists():
    raise SystemExit(f"Refusing to overwrite {a.output}")

with zipfile.ZipFile(a.recording) as z, tempfile.TemporaryDirectory() as temp:
    names = [n for n in z.namelist() if not n.endswith("/")]
    def select(suffix):
        matches = [n for n in names if n.lower().endswith(suffix)]
        if len(matches) != 1:
            raise ValueError(f"Expected one {suffix}; found {matches}")
        return matches[0]

    def table(suffix, columns):
        with z.open(select(suffix)) as f:
            rows = list(csv.reader(line.decode("utf-8-sig") for line in f))
        rows = [row for row in rows if row and any(v.strip() for v in row)]
        if any(len(row) != columns for row in rows):
            raise ValueError(f"Unexpected CSV structure: {suffix}")
        ts = np.array([int(row[-1]) for row in rows], dtype=np.int64)
        vs = np.array([[float(v) for v in row[:-1]] for row in rows])
        if len(ts) < 2 or np.any(np.diff(ts) <= 0) or not np.isfinite(vs).all():
            raise ValueError(f"Invalid data: {suffix}")
        return ts, vs

    cam, _ = table("timestamps.csv", 1)
    acc_t, acc = table("accel.csv", 4)
    gyro_t, gyro = table("gyro.csv", 4)
    keep = (gyro_t >= acc_t[0]) & (gyro_t <= acc_t[-1])
    gyro_t, gyro = gyro_t[keep], gyro[keep]
    if len(gyro_t) < 2 or gyro_t[0] > cam[0] or gyro_t[-1] < cam[-1]:
        raise ValueError("IMU overlap does not cover the entire camera recording")
    base = min(int(gyro_t[0]), int(cam[0]))
    acc_interp = np.column_stack([
        np.interp(gyro_t-base, acc_t-base, acc[:, i]) for i in range(3)
    ])
    print("Camera frames:", len(cam), "duration:", (cam[-1]-cam[0])/1e9)
    print("IMU samples:", len(gyro_t), "rate Hz:",
          (len(gyro_t)-1)*1e9/(gyro_t[-1]-gyro_t[0]))
    print("Maximum IMU gap ms:", np.max(np.diff(gyro_t))/1e6)
    print("Median acceleration norm:", np.median(np.linalg.norm(acc,axis=1)))

    video = Path(temp)/"original.mp4"
    with z.open(select(".mp4")) as src, video.open("wb") as dst:
        shutil.copyfileobj(src, dst)
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise ValueError("Cannot decode video")
    reported = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if reported and reported != len(cam):
        raise ValueError(f"Video reports {reported} frames; CSV has {len(cam)}")
    bridge = CvBridge()
    def stamp(msg, t, frame):
        ns = int(t)-base+1_000_000_000
        msg.header.stamp.sec, msg.header.stamp.nanosec = divmod(ns,1_000_000_000)
        msg.header.frame_id = frame
        return ns
    def images():
        for timestamp in cam:
            ok, frame = cap.read()
            if not ok:
                raise ValueError("Video ended before timestamp CSV")
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            if gray.shape != (720,1280):
                raise ValueError(f"Expected 1280x720 image, got {gray.shape}")
            msg = bridge.cv2_to_imgmsg(gray, encoding="mono8")
            ns = stamp(msg,timestamp,"cam0")
            yield ns, "/cam0/image_raw", msg
        if cap.read()[0]:
            raise ValueError("Video has extra frames")
    def imus():
        for timestamp, av, gv in zip(gyro_t,acc_interp,gyro):
            msg = Imu()
            ns = stamp(msg,timestamp,"imu0")
            msg.linear_acceleration.x,msg.linear_acceleration.y,msg.linear_acceleration.z = map(float,av)
            msg.angular_velocity.x,msg.angular_velocity.y,msg.angular_velocity.z = map(float,gv)
            msg.orientation_covariance[0] = -1.0
            yield ns, "/imu0", msg
    a.output.parent.mkdir(parents=True,exist_ok=True)
    writer = rosbag2_py.SequentialWriter()
    writer.open(rosbag2_py.StorageOptions(uri=str(a.output),storage_id="sqlite3"),
                rosbag2_py.ConverterOptions("cdr","cdr"))
    for i,(name,kind) in enumerate([("/cam0/image_raw","sensor_msgs/msg/Image"),("/imu0","sensor_msgs/msg/Imu")]):
        writer.create_topic(rosbag2_py.TopicMetadata(id=i,name=name,type=kind,serialization_format="cdr"))
    count = {"/cam0/image_raw":0,"/imu0":0}
    try:
        for ns,name,msg in heapq.merge(images(),imus(),key=lambda item: item[0]):
            writer.write(name,serialize_message(msg),ns)
            count[name] += 1
    finally:
        cap.release()
        del writer
    print("Conversion complete:",count)
    print("Bag:",a.output)
