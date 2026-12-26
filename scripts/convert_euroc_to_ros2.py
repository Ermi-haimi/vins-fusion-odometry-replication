#!/usr/bin/env python3

import csv
import heapq
from pathlib import Path

import cv2
import rosbag2_py
from cv_bridge import CvBridge
from sensor_msgs.msg import Image, Imu
from rclpy.serialization import serialize_message


DATASET = Path.home() / "datasets/euroc/MH_03_medium/mav0"
OUTPUT = Path.home() / "datasets/euroc/MH_03_ros2"

CAM_TOPIC = "/cam0/image_raw"
IMU_TOPIC = "/imu0"

bridge = CvBridge()


def read_csv(path, sensor):
    with path.open() as file:
        reader = csv.reader(file)
        previous = -1

        for row in reader:
            if not row or row[0].startswith("#"):
                continue

            timestamp = int(row[0])

            if timestamp <= previous:
                raise ValueError(f"Invalid timestamp in {path}")

            previous = timestamp

            yield timestamp, sensor, row[1:]


def set_timestamp(msg, timestamp):
    msg.header.stamp.sec = timestamp // 1_000_000_000
    msg.header.stamp.nanosec = timestamp % 1_000_000_000


def camera_message(timestamp, data):
    path = DATASET / "cam0/data" / data[0]

    image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)

    if image is None:
        raise FileNotFoundError(path)

    if image.shape != (480, 752):
        raise ValueError(f"Unexpected image size: {path}")

    msg = bridge.cv2_to_imgmsg(image, encoding="mono8")

    set_timestamp(msg, timestamp)
    msg.header.frame_id = "cam0"

    return msg


def imu_message(timestamp, data):
    wx, wy, wz, ax, ay, az = map(float, data)

    msg = Imu()

    set_timestamp(msg, timestamp)
    msg.header.frame_id = "imu0"

    msg.angular_velocity.x = wx
    msg.angular_velocity.y = wy
    msg.angular_velocity.z = wz

    msg.linear_acceleration.x = ax
    msg.linear_acceleration.y = ay
    msg.linear_acceleration.z = az

    # The raw IMU does not provide orientation.
    msg.orientation_covariance[0] = -1.0

    return msg


def main():
    if OUTPUT.exists():
        raise FileExistsError(f"Output already exists: {OUTPUT}")

    writer = rosbag2_py.SequentialWriter()

    writer.open(
        rosbag2_py.StorageOptions(
            uri=str(OUTPUT),
            storage_id="sqlite3"
        ),
        rosbag2_py.ConverterOptions("cdr", "cdr")
    )

    for topic, msg_type in [
        (CAM_TOPIC, "sensor_msgs/msg/Image"),
        (IMU_TOPIC, "sensor_msgs/msg/Imu")
    ]:
        writer.create_topic(
            rosbag2_py.TopicMetadata(
                id=0,
                name=topic,
                type=msg_type,
                serialization_format="cdr"
            )
        )

    camera = read_csv(DATASET / "cam0/data.csv", "camera")
    imu = read_csv(DATASET / "imu0/data.csv", "imu")

    camera_count = 0
    imu_count = 0

    print("Converting EuRoC dataset...")

    for timestamp, sensor, data in heapq.merge(camera, imu):

        if sensor == "camera":
            msg = camera_message(timestamp, data)
            topic = CAM_TOPIC
            camera_count += 1

        else:
            msg = imu_message(timestamp, data)
            topic = IMU_TOPIC
            imu_count += 1

        writer.write(topic, serialize_message(msg), timestamp)

        total = camera_count + imu_count

        if total % 2000 == 0:
            print(f"Processed {total} messages")

    del writer

    if (camera_count, imu_count) != (2700, 27008):
        raise ValueError("Unexpected sensor message counts")

    print("Conversion successful!")
    print("Camera images:", camera_count)
    print("IMU messages:", imu_count)
    print("Total:", camera_count + imu_count)
    print("Output:", OUTPUT)


if __name__ == "__main__":
    main()
