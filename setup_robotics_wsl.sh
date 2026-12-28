#!/usr/bin/env bash
set -eo pipefail
cd "$HOME"
echo "=== Install Ubuntu and ROS dependencies ==="
sudo -v
sudo apt-get update
sudo apt-get install -y curl git software-properties-common
sudo add-apt-repository -y universe
if ! dpkg-query -W -f='${Status}' ros2-apt-source 2>/dev/null | grep -q 'install ok installed'; then
  version=$(curl -fsSL -o /dev/null -w '%{url_effective}' https://github.com/ros-infrastructure/ros-apt-source/releases/latest | awk -F/ '{print $NF}')
  code=$(. /etc/os-release; echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
  test "$code" = noble
  curl -fL --retry 3 -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${version}/ros2-apt-source_${version}.${code}_all.deb"
  sudo dpkg -i /tmp/ros2-apt-source.deb
fi
sudo apt-get update
sudo apt-get install -y ros-jazzy-ros-base ros-jazzy-rviz2 ros-jazzy-cv-bridge ros-jazzy-image-transport ros-jazzy-message-filters ros-jazzy-tf2-ros ros-jazzy-visualization-msgs ros-jazzy-nav-msgs ros-jazzy-rosbag2-storage-mcap python3-colcon-common-extensions python3-opencv python3-numpy python3-venv build-essential cmake libeigen3-dev libgoogle-glog-dev libgflags-dev libopencv-dev

echo "=== Restore project ==="
repo="$HOME/vins-fusion-odometry-replication"
src="$HOME/vins_fusion_ws/src/vins_fusion_ros2"
mkdir -p "$HOME/vins_fusion_ws/src" "$HOME/robotics_deps" "$HOME/output/logs"
if [ ! -d "$repo/.git" ]; then
  git clone https://github.com/Ermi-haimi/vins-fusion-odometry-replication.git "$repo"
fi
if [ ! -d "$src/.git" ]; then
  git clone https://github.com/yangfuyuan/vins_fusion_ros2.git "$src"
  git -C "$src" checkout 0cdd0224b210ec40fdd951eca8a1973c18a7dc26
fi
for patch in ros2_jazzy_compatibility.patch estimator_thread_safety_and_diagnostics.patch; do
  if git -C "$src" apply --reverse --check "$repo/patches/$patch" 2>/dev/null; then
    echo "Already applied: $patch"
  else
    git -C "$src" apply --check "$repo/patches/$patch"
    git -C "$src" apply "$repo/patches/$patch"
  fi
done

echo "=== Build Ceres 2.1 ==="
deps="$HOME/robotics_deps"
if [ ! -f "$deps/ceres-install/lib/cmake/Ceres/CeresConfig.cmake" ]; then
  if [ ! -d "$deps/ceres-2.1/.git" ]; then
    git clone --depth 1 --branch 2.1.0 https://github.com/ceres-solver/ceres-solver.git "$deps/ceres-2.1"
  fi
  cmake -S "$deps/ceres-2.1" -B "$deps/ceres-build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$deps/ceres-install" -DBUILD_TESTING=OFF -DBUILD_EXAMPLES=OFF -DBUILD_BENCHMARKS=OFF -DSUITESPARSE=OFF -DCXSPARSE=OFF -DEIGENSPARSE=ON -DLAPACK=OFF
  cmake --build "$deps/ceres-build" --parallel 2
  cmake --install "$deps/ceres-build"
fi

echo "=== Build VINS-Fusion ==="
cd "$HOME/vins_fusion_ws"
source /opt/ros/jazzy/setup.bash
MAKEFLAGS="-j2" CMAKE_BUILD_PARALLEL_LEVEL=2 colcon build --symlink-install --packages-select vins_fusion_ros2 --executor sequential --cmake-args -DCeres_DIR="$deps/ceres-install/lib/cmake/Ceres"
source install/setup.bash
ros2 pkg executables vins_fusion_ros2
echo "=== WSL setup completed ==="
