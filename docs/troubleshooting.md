# Build and Troubleshooting Log

## Issue 1: Ceres 2.2 incompatibility

Environment: Ubuntu 24.04, ROS 2 Jazzy.

The initial VINS-Fusion build failed because
Ceres 2.2 removed the LocalParameterization API.

Proposed solution: Build Ceres 2.1.0 separately
without replacing the system installation.

## Issue 2: Missing CXSparse header

Ceres 2.1 compilation stopped at 47%.

Error: fatal error: cs.h: No such file or directory

Proposed solution: Disable CXSparse and SuiteSparse
and enable Eigen sparse linear algebra.

Status: Awaiting rebuild verification.
