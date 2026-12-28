# VINS-Fusion odometry replication

**Introduction to Robotics and Intelligent Systems** — Combination 23 (Paper 9, VINS-Fusion; Paper 10, VINS-Mono).

Individual benchmark replication: Ermias Haimanot. Bonus task 5 partner: Samrawit Asfaw.

## Results

EuRoC MH_03_medium, full stereo + IMU (0.2x playback):

| Metric | MH03_run6 |
|---|---:|
| Estimated poses | 1669 |
| Sensor-time coverage | 133.90 s |
| Absolute translational pose error RMSE (SE(3) alignment; no scale correction) | 0.441540 m |
| Relative translational pose error RMSE (1 m, all pairs, no alignment) | 0.050777 m |

See [APE plot](results/plots/MH03_run6_ape.pdf) and [RPE plot](results/plots/MH03_run6_rpe.pdf).
The four monocular–inertial benchmark attempts diverged. They are retained as failed experiments.

## Reproduce the benchmark

The experiment used Ubuntu 24.04.5 LTS and ROS 2 Jazzy, four virtual CPUs and 5.8 GiB RAM. Install ROS 2 Jazzy, colcon, the OpenCV/Eigen/glog/gflags dependencies and ROS cv_bridge. See [environment](docs/hardware_environment.md) and [troubleshooting](docs/troubleshooting.md).

1. Clone this repository into ~/vins-fusion-odometry-replication. Clone the separately maintained [ROS 2 port](https://github.com/yangfuyuan/vins_fusion_ros2) into ~/vins_fusion_ws/src/vins_fusion_ros2 and check out 0cdd0224b210ec40fdd951eca8a1973c18a7dc26 (2026.03.27). Apply the two patches in patches/ to the port, not to this repository.
2. Build Ceres Solver 2.1.0 in a separate installation with SuiteSparse and CXSparse disabled and EigenSparse enabled. Build the ROS 2 package with -DCeres_DIR pointing to its installed CMake configuration. Source both ROS and the resulting workspace. See setup_robotics_wsl.sh for the environment rebuild used for the phone experiment, and troubleshooting.md for the original VM fixes.
3. Download and extract EuRoC MH_03_medium into ~/datasets/euroc/MH_03_medium with its mav0 directory. The repository's download_euroc.py implements the original resumable dataset-download workflow.
4. From the repository root, execute:

```bash
source /opt/ros/jazzy/setup.bash
source ~/vins_fusion_ws/install/setup.bash
python3 scripts/convert_stereo_full.py
python3 scripts/run_stereo_full.py
```

The full-sequence helpers were restored from the tracked short-test scripts. They reproduce the full 135 s input flow. The original measured output is not replaced. The runner uses the ROS 2 port's euroc_stereo_imu_config.yaml and records /odometry from an MCAP bag at 0.2x playback.

Evaluate with evo installed in a virtual environment:

```bash
mkdir -p results/metrics results/plots
evo_ape euroc ~/datasets/euroc/MH_03_medium/mav0/state_groundtruth_estimate0/data.csv results/trajectories/MH03_run6.txt --align --save_results results/metrics/MH03_run6_ape.zip --save_plot results/plots/MH03_run6_ape.pdf
evo_rpe euroc ~/datasets/euroc/MH_03_medium/mav0/state_groundtruth_estimate0/data.csv results/trajectories/MH03_run6.txt --delta 1 --delta_unit m --all_pairs --pose_relation trans_part --save_results results/metrics/MH03_run6_rpe.zip --save_plot results/plots/MH03_run6_rpe.pdf
python3 scripts/visualize_trajectory.py MH03_run6
```

The replay script publishes /vins_trajectory for visualization in RViz (Fixed Frame: world, Path display).

## Bonus task 5: own smartphone data

Samsung Galaxy S23 Ultra: 1280 x 720 camera calibrated using 111 checkerboard views (0.485 px RMS). The closed-loop recording contained 1483 frames and 10398 synchronized IMU samples. Camera-to-IMU extrinsics were not independently calibrated.

The phone experiment was run under Ubuntu 24.04 in WSL2 after the original VM desktop stopped opening. Three runs recorded pose estimates, but all diverged. Run 3 used a new rectangular walking recording of 70.269 s (2108 frames, 14817 synchronized IMU samples).

| Configuration | Endpoint displacement |
|---|---:|
| Online extrinsic refinement | 606.880 m |
| Fixed initial extrinsic guess (run 2) | 803.465 m |
| Repeat walk with online extrinsics (run 3) | 756.255 m |

These are failed trajectory estimates; they are not the real walking distance. See [bonus experiment](docs/bonus_experiment.md), [calibration](results/calibration/), and configs/S23_walk1, configs/S23_walk2 and configs/S23_walk3. Raw phone recordings are not published; the conversion script accepts the original OpenCamera Sensors ZIP.

```bash
python3 scripts/convert_s23_to_ros2.py /path/to/walk.zip ~/datasets/phone/S23_walk
python3 scripts/run_phone_experiment.py ~/datasets/phone/S23_walk results/calibration/s23_pinhole.yaml --port-side right --run S23_walk1 --rate 0.2
python3 scripts/run_phone_experiment.py ~/datasets/phone/S23_walk results/calibration/s23_pinhole.yaml --port-side right --run S23_walk2 --rate 0.2 --fixed-extrinsics
python3 scripts/convert_s23_to_ros2.py /path/to/S23_walk_retry.zip ~/datasets/phone/S23_walk_retry
python3 scripts/run_phone_experiment.py ~/datasets/phone/S23_walk_retry results/calibration/s23_pinhole.yaml --port-side right --run S23_walk3 --rate 0.2
```

See the source paper for [VINS-Fusion](https://arxiv.org/abs/1901.03638) and [VINS-Mono](https://arxiv.org/abs/1708.03852). The original VINS-Mono implementation was reviewed, not independently run.
