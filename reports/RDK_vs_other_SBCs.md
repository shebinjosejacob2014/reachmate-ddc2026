# RDK S100P vs typical single-board computers for ReachMate

Measured on our RDK S100P, 2026-12-06, with `tools/bench_compute.py` and `tools/seg_smoke.py`, run at low priority, arm idle. Raw numbers are in `logs/bench_compute.json` and `logs/bench_seg.json` on the board. typical single-board computer figures are published numbers; we did not measure them ourselves.

## What one ReachMate frame needs (30 fps camera)

| Stage | Where it runs | Measured on RDK S100P |
|---|---|---|
| YOLO11n-pose, 640x640 | BPU | **2.65 ms** BPU (p95 2.83); 5.2 ms with pre/post |
| YOLO11n-seg person mask, 640x640 | BPU | **2.56 ms** BPU (p95 2.94); 8.9 ms with pre/post |
| Mask + depth → 3D body cloud (3000 pts) + arm self-exclusion | CPU | 12–14 ms |
| Pose + seg + cloud, all running together on live camera | BPU + CPU | **30 fps pose and 30 fps seg (camera-limited)**; CPU 27 % mean, BPU 6.5 % mean (8 % max), 52 °C |
| Seg alone / seg + pose alternating (offline) | BPU | 112 fps / 71.5 pairs per second |
| 3D target search, 60 candidates (IK + path + body checks) | CPU | 1 core: 113 s; **6 cores: 20 s (5.6x)** |
| IK solve, random targets | CPU, 1 core | 530 ms p50 (715 p95)* |
| Arm servo stream | CPU | 50 Hz, running at the same time |

\* Random targets include unreachable ones, which exhaust all seeds. Reachable session targets measured 0.24 s each earlier the same day.

## a typical single-board computer (published)

| Setup | Nano YOLO, 640 | Source |
|---|---|---|
| Typical SBC CPU, NCNN | about **65–95 ms per frame** for detection (YOLO26n 67 ms, YOLO11n about 94 ms); pose heads add more | [Ultralytics](https://www.ultralytics.com/blog/raspberry-pi-object-detection), [Arm](https://learn.arm.com/learning-paths/embedded-and-microcontrollers/yolo26-arm-runtime/compare-performance/), [Ultralytics community](https://community.ultralytics.com/t/raspberry-pi-5-crash-when-running-yolov11n-ncnn/1525) |
| Typical SBC + add-on accelerator, YOLOv8 pose | about **27–30 fps** | [Seeed](https://wiki.seeedstudio.com/yolov8_pose_estimation_on_recomputer_r1000_with_hailo_8l/), [Elektor](https://www.elektormagazine.com/labs/pi-5hailo8l-ai-powered-fall-identification-recording-project) |

## Honest comparison

- **Typical SBC, CPU only:** pose alone would run at about 10 fps and use the CPU fully. That leaves nothing for segmentation, depth fusion, the 50 Hz servo stream or target planning. **It cannot run ReachMate.**
- **Typical SBC + add-on accelerator:** this could run the **pose model alone** at camera rate. Adding segmentation on the same accelerator would roughly halve that rate. The Pi's 4 Cortex-A76 cores would then have to carry the body cloud, servo loop and planning together. Our search alone keeps 6 cores busy for 20 s. On 4 slower-clocked cores it would take about 30 s or more, with the servo loop competing for CPU. A Pi with an add-on AI accelerator could run a reduced ReachMate (pose only, fewer targets, slower planning), but not this pipeline at these rates.
- **RDK S100P:** pose and segmentation both run at the full 30 fps camera rate, while using **under 10 % of the BPU and about a quarter of the CPU**. Planning uses all 6 cores at 5.6x, and the 50 Hz arm control runs alongside on the same board. We have **headroom**: about 90 % of the BPU is free for more models, such as hand landmarks or a second camera.

## Slide version

1. Two neural networks (body pose + body segmentation) run at full camera rate on the RDK BPU: about 2.6 ms each, under 10 % BPU load.
2. Depth fusion, 50 Hz arm control and 6-core parallel target planning (5.6x faster) run alongside on the same board, with about 27 % CPU used.
3. A a typical single-board computer needs about 65–95 ms for one nano YOLO on its CPU. Even with an add-on AI accelerator, it couldn't run this whole pipeline concurrently.
