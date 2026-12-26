#!/usr/bin/env python3
import heapq
import cv2
import rosbag2_py
from pathlib import Path
from rclpy.serialization import serialize_message

from convert_euroc_to_ros2 import (
    DATASET, read_csv, imu_message, bridge, set_timestamp
)

OUTPUT = Path.home() / "datasets/euroc/MH03_stereo_test"

if OUTPUT.exists():
    raise FileExistsError(OUTPUT)

writer = rosbag2_py.SequentialWriter()
writer.open(
    rosbag2_py.StorageOptions(
        uri=str(OUTPUT), storage_id="sqlite3"
    ),
    rosbag2_py.ConverterOptions("cdr", "cdr")
)

topics = {
    "cam0": "/cam0/image_raw",
    "cam1": "/cam1/image_raw",
    "imu0": "/imu0"
}

for i, (sensor, topic) in enumerate(topics.items()):
    writer.create_topic(
        rosbag2_py.TopicMetadata(
            id=i,
            name=topic,
            type="sensor_msgs/msg/Imu" if sensor=="imu0"
                 else "sensor_msgs/msg/Image",
            serialization_format="cdr"
        )
    )

streams = [
    read_csv(DATASET / sensor / "data.csv", sensor)
    for sensor in topics
]

counts = dict.fromkeys(topics, 0)
start = None

for timestamp, sensor, data in heapq.merge(*streams):
    if start is None:
        start = timestamp

    if timestamp - start >= 45_000_000_000:
        break

    if sensor == "imu0":
        msg = imu_message(timestamp, data)
    else:
        path = DATASET / sensor / "data" / data[0]
        image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)

        if image is None or image.shape != (480,752):
            raise ValueError(str(path))

        msg = bridge.cv2_to_imgmsg(image, encoding="mono8")
        set_timestamp(msg, timestamp)
        msg.header.frame_id = sensor

    writer.write(topics[sensor], serialize_message(msg), timestamp)
    counts[sensor] += 1

del writer

print("Stereo conversion complete!")
print(counts)

assert counts["cam0"] == counts["cam1"] > 0
assert counts["imu0"] > 0
