# Robust 3D hand localisation with one fixed RGB-D camera under robot-arm occlusion

Setup recap (from assignment): Orbbec Gemini 336L about 1 m from the person, looking down; YOLO11n-pose on RDK S100P BPU; AIRBOT P7 arm with FK, a capsule model and camera-to-base calibration (1-2 cm). Failures seen so far: the wrist keypoint gets occluded, its depth comes from the arm or background, so the position jumps; edge depth is unreliable; the 2D robot mask flickers.

## 1. Hand landmark and segmentation models for the edge board

### Takeaway
The best quick option is D-Robotics' own BPU port of MediaPipe palm detection plus hand landmarks. It is documented for the RDK S100 at about 1114 FPS for the 224x224 landmark model, but it is a TROS/ROS 2 C++ package, not a Python API. The fallback is the official MediaPipe wheel: PyPI now ships a `manylinux_2_28_aarch64` wheel (mediapipe 1.3.0), which should install on Ubuntu 22.04 (glibc 2.35) and run Hand Landmarker on the CPU. Neither route gives 3D in camera space; both give 2D landmarks that you still need to lift with depth.

### Cited Findings
- D-Robotics documents "Hand Keypoints and Gesture Recognition (MediaPipe)" for RDK X5 and **RDK S100 / S100P** (Ubuntu 22.04, Humble). It is two-stage: `palm_det_192_192` (palm detection) then `hand_224_224` (21 landmarks). Reported inference rate is 911.98 FPS on X5 and **1114 FPS on S100**. Install with `tros-humble-palm-detection-mediapipe` and `tros-humble-hand-landmarks-mediapipe`, run with `ros2 launch hand_landmarks_mediapipe hand_landmarks.launch.py`, with `CAM_TYPE` set to mipi, usb or fb. Outputs are hand keypoints plus a gesture attribute (Palm = 5, ThumbUp = 2, ...). The sample log shows "infer time ms: 71" next to a "0.87 ms" figure, so the end-to-end latency on the page is ambiguous. — [D-Robotics RDK doc](https://d-robotics.github.io/rdk_doc/en/Robot_development/boxs/body/hand_lmk_gesture_mediapipe)
- The `hand_landmarks_mediapipe` repo lists RDK X5, S100 and S600 (S100P is not named). The model is `config/hand_224_224.hbm`, the code is C++/CMake on `hobot_dnn`, it subscribes to `/hbmem_img` or `/image_raw`, publishes `hobot_msgs/ai_msgs/PerceptionTargets` on `/hand_landmarks_mediapipe`, and is Apache-2.0. No standalone Python usage is documented. — [GitHub D-Robotics/hand_landmarks_mediapipe](https://github.com/D-Robotics/hand_landmarks_mediapipe); palm stage: [palm_detection_mediapipe](https://github.com/D-Robotics/palm_detection_mediapipe)
- The older D-Robotics `hand_lmk_detection` (handLMKs) package takes hand boxes from `mono2d_body_detection`. It lists X3, X5 and Ultra **but not S100**, at 806 FPS on X3 and 948 FPS on X5. — [D-Robotics hand_lmk_detection](https://d-robotics.github.io/rdk_doc/en/Robot_development/boxs/body/hand_lmk_detection)
- The S-series model zoo (`rdk_model_zoo` branch `rdk_s` / `rdk_model_zoo_s`) has YOLO11-Pose (`yolo11n_pose_nashe_640x640_nv12.hbm`, COCO 17 keypoints). No hand-keypoint model was found in the zoo listing. — [RDK S Model Zoo guide](https://d-robotics.github.io/rdk_doc/en/Algorithm_Application/model_zoo/rdk_s_guide); [YOLO11 Pose sample](https://d-robotics.github.io/rdk_s_doc/en/Algorithm_Application/C++_Sample/Ultralytics_YOLO11_Pose)
- A community Hugging Face repo, "ViTPose-S whole-body for RDK S100/S100P — 133 keypoints", exists. COCO-WholeBody's 133 points include 21 per hand. I could not open the page, so latency and accuracy are unverified. — [huggingface ruisv/bcdl-vitpose-wholebody](https://huggingface.co/ruisv/bcdl-vitpose-wholebody)
- MediaPipe Hand Landmarker is a bundle of a palm detector (192x192) and a landmark model (224x224), float16. It outputs 21 landmarks per hand plus "world landmarks" in metres, with the origin at the hand's geometric centre, so these are relative and carry no camera depth. The landmark model was trained on about 30K real images plus synthetic hands. Whole-pipeline latency on a Pixel 6 is **17.12 ms CPU** and 12.27 ms GPU. Options: `num_hands`, `min_hand_detection_confidence` (0.5), `min_hand_presence_confidence` (0.5; below it, palm detection re-runs), `min_tracking_confidence` (0.5). Running modes are IMAGE, VIDEO and LIVE_STREAM in Python. — [Google MediaPipe Hand Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker)
- PyPI mediapipe **1.3.0** ships `mediapipe-1.3.0-py3-none-manylinux_2_28_aarch64.whl` (41.9 MB). Classifiers list Python 3.9-3.14. — [PyPI mediapipe](https://pypi.org/project/mediapipe/#files). Older versions had aarch64 install problems, e.g. pip rejecting a `manylinux_2_17_aarch64` wheel — [GitHub issue #4673](https://github.com/google-ai-edge/mediapipe/issues/4673). Community aarch64 wheels: [PINTO0309/mediapipe-bin](https://awesome.ecosyste.ms/projects/github.com%2FPINTO0309%2Fmediapipe-bin)
- RTMPose-m hand (256x256) scores PCK@0.2 = 0.815, AUC 0.837, EPE 4.51 px on COCO-WholeBody-Hand val. — [MMPose hand RTMPose README mirror](https://cdn05042023.gitlink.org.cn/OpenMMLab/mmpose/src/branch/main/configs/hand_2d_keypoint/rtmpose/README.md). No hand-specific CPU latency was published. Body RTMPose-m in ONNX on CPU runs about 11 ms ([MMPose benchmark mirror](https://cdn05042023.gitlink.org.cn/OpenMMLab/mmpose/src/branch/main/projects/rtmpose/benchmark)), and whole-body RTMPose-m about 13.5 ms ([RTMW paper](https://arxiv.org/pdf/2407.08634)).
- Occlusion behaviour: in DexYCB's handover baseline, hand-segmentation failures led to hand-colliding grasps "when the hand is partially occluded by the object". — [DexYCB arXiv 2104.04631](https://arxiv.org/pdf/2104.04631). Another paper reports that robot-mounted camera limits cause "frequent hand occlusions in the later stages of a handover", which reduces hand-pose reliability. — [arXiv 2610.08003](https://arxiv.org/pdf/2610.08003)

### Inferences
- In MediaPipe, palm detection drives re-acquisition. Once the gripper covers part of the palm at 2-5 cm, the presence score is likely to drop below 0.5 and the hand is lost, exactly at the critical moment. Use hand landmarks to **refine the target before the close approach** (palm centre = mean of landmarks 0, 5, 9, 13, 17), not as the sole signal in the last centimetres.
- The YOLO wrist plus forearm direction (elbow to wrist) already gives a palm estimate: palm centre ≈ wrist + about 0.08-0.10 m along the forearm direction (typical adult palm length). The adult-palm figure is from general anthropometry, not checked here. This costs no extra model and is likely the cheapest improvement.
- Effort ranking:
  1. Forearm extrapolation from YOLO keypoints: under 1 h.
  2. MediaPipe aarch64 wheel on the CPU, run only on a ROI crop around the wrist: about 1-2 h if the wheel installs. A latency of tens of ms on the A78AE cores is plausible but unmeasured.
  3. D-Robotics TROS MediaPipe package with a ROS 2 bridge: 2-4 h.
  4. Converting RTMPose or ViTPose to `.hbm`: more than a day, so not for a 1-day build.

### Gaps
- No measured MediaPipe Hand Landmarker latency on the RDK S100 CPU (Cortex-A78AE) was found. Benchmark it on the board.
- It is unverified whether mediapipe 1.x still exposes `mp.tasks.vision.HandLandmarker` with the same Python API, and whether the `py3-none` aarch64 wheel loads on Python 3.10 / glibc 2.35. Test `uv pip install mediapipe==1.3.0` on the board. If it fails, pin the last 0.10.x release that has an aarch64 wheel (not checked).
- No published accuracy of MediaPipe or RTMPose hands under *robot-gripper* occlusion was found.
- Specs for the community ViTPose whole-body S100 model are unavailable (page fetch failed).

## 2. Depth-based hand region extraction (blob near the wrist or forearm end)

### Takeaway
The classic depth pipeline is well established and cheap in numpy/OpenCV, and it does not depend on the wrist pixel itself being visible. The steps:
1. Seed from the wrist/forearm keypoints.
2. Region-grow or threshold a depth band.
3. Remove robot pixels.
4. Cut at the wrist.
5. Take the palm centre as the distance-transform maximum.
6. Report depth as the median over the palm core.

### Cited Findings
- The palm centre is the maximum of the distance transform of the binary hand mask. — [arXiv 1304.4662](https://arxiv.org/pdf/1304.4662v1.pdf)
- Palm radius = the radius of the largest inscribed circle. The hand is separated from the arm at the wrist using that radius (minimum distance from the centre to the contour). — [PMC8512249](https://pmc.ncbi.nlm.nih.gov/articles/PMC8512249/table/array1); [Marin et al., palm area detection](https://giuliomarin.github.io/publications/conferences/marin13palm.pdf)
- Marin et al. grow a circle from an initial centre while it still fits the palm samples, then refine the centre. — [Marin 2013](https://giuliomarin.github.io/publications/conferences/marin13palm.pdf)
- Patent approach: choose the forearm-cut direction from the bounding-shape aspect ratio, and use the depth distribution to choose where to cut. — [US 8379987](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8379987)
- In a handover system, Rosenberger et al. used PSPNet (ResNet-50) hand segmentation trained on EgoHands (4,400 training frames), with mIoU 0.897 and pixel accuracy 0.986. It sometimes also segments bare skin. — [Rosenberger et al. RA-L 2021, ar5iv](https://ar5iv.labs.arxiv.org/html/2006.01797)

### Inferences (concrete recipe for this rig)
1. Work in the aligned depth image. Mask out robot pixels first (section 3).
2. Seed point = wrist keypoint, or, if its confidence is low, a point 0.3-0.5 of the way from elbow to wrist (forearm mid-distal). The forearm is usually still visible when the gripper covers the palm.
3. Seed depth = median valid depth in a small patch at the seed after robot removal. Take the band [z_seed - 0.10 m, z_seed + 0.10 m] (no source for the band width; tune it).
4. `cv2.floodFill` on the depth image with lo/hi diff of about 1-2 cm (gradient-limited growing), or connected components on the band mask. Keep the component containing the seed. Limit it to a ROI box of about 0.25 m around the wrist, projected to pixels.
5. Wrist cut: project the forearm axis (elbow to wrist) into 2D and keep pixels beyond the wrist along that axis.
6. Palm centre = argmax of `cv2.distanceTransform` on the eroded mask. Depth = median of pixels within 0.5 x the inscribed radius of that centre. This removes edge and flying-pixel contamination by construction.
7. Optionally fit a plane to the palm core (`cv2.fitPlane` is not available, so use numpy SVD) to get the palm normal. This helps check that the palm faces the gripper.
- This is more robust than a single keypoint's 9x9 percentile because it (a) averages hundreds of interior pixels, (b) excludes edges via the distance transform, and (c) can be seeded from the forearm when the wrist is hidden. It fails when the robot fingers touch the palm and share its depth. Then only the robot-model subtraction (section 3) or freezing (section 4) helps.

### Gaps
- No published accuracy numbers for distance-transform palm centres on a stereo camera at about 1 m were found.

## 3. Robot self-filtering (render robot into depth, remove pixels)

### Takeaway
Standard practice is to render the robot model from the camera's viewpoint and remove measured pixels that are within a threshold of the rendered depth or behind it, with inflated geometry (scale about 1.05, padding about 1-2 cm). The ROS packages are GPU/OpenGL or ROS-1 based. For this rig, a numpy z-buffer of the existing capsules is the practical route, and it fixes the flicker because it is computed from FK, not from image segmentation.

### Cited Findings
- `realtime_urdf_filter`: an OpenGL shader renders a virtual depth map from the URDF and camera parameters and compares it per pixel with the measured depth. Pixels with |measured - virtual| < `depth_distance_threshold` are replaced with `filter_replace_value`. It needs GLSL 1.40+ and GLEW 1.6, was verified on ROS Indigo, and is noted to work well "as long as TF latency is not too high". — [code-iai/realtime_urdf_filter](https://github.com/code-iai/realtime_urdf_filter); [fork](https://github.com/t-thanh/realtime_urdf_filter)
- `rgbd_self_filter` renders the robot from the sensor's view and subtracts points that intersect the meshes. Expected time is about **50-70 ms for a 640x480 cloud**. — [ROS wiki rgbd_self_filter](https://wiki.ros.org/rgbd_self_filter)
- `robot_body_filter` (Pecka) does containment and shadow tests with configurable default and per-link inflation (scale and padding), with separate inflation for contains vs shadow tests. A user example uses `scale: 1.07, padding: 0.01`. — [robot_body_filter](https://www.github.com/peci1/robot_body_filter); [ROS Answers example](https://answers.ros.org/question/362009/how-to-implement-the-robot-body-filter/)
- `robot_self_filter_control` (ROS 2): start with scale 1.0 and padding 0.01-0.05 m, and expect larger padding to remove valid points. — [leberert/robot_self_filter_control](https://github.com/leberert/robot_self_filter_control)
- MoveIt also has a depth self-filter nodelet (`depth_self_filter`). — [moveit_ros_perception source](https://docs.ros.org/en/kinetic/api/moveit_ros_perception/html/depth__self__filter__nodelet_8cpp_source.html)
- Recent (2026) example of RGB-D self-filtering as the first pipeline stage, for an impact-hammer robot. — [arXiv 2607.20748](https://arxiv.org/pdf/2607.20748)

### Inferences (numpy capsule implementation, about 2-3 h)
- Per frame: FK gives the capsule endpoints in the base frame, which are transformed to the camera frame with T_cam_base. For each capsule, project the segment's bounding box to get a pixel ROI. For the pixels in that ROI, intersect the pixel ray with the capsule (ray to line-segment distance ≤ r + pad, solved in closed form) to get the entry depth z_robot(u,v). Keep the minimum over capsules (z-buffer). Cost scales with the number of ROI pixels; at 640x400 with about 8 capsules this is likely a few ms in vectorised numpy (estimate, not measured).
- Simpler variant without ray casting: label as robot any back-projected 3D point whose distance to any capsule axis is < r + pad. This is a point-to-segment distance, fully vectorised: for N points and K capsules it is N x K. Restrict N to the hand ROI (a few thousand points) and it costs well under 1 ms. This is the same "containment test" idea as robot_body_filter.
- Also remove pixels *behind* the rendered robot (the shadow test). These are where the robot hides the hand, so they must be treated as unknown, not as background.
- Padding should cover the 1-2 cm calibration error plus latency. At 30 fps with the arm slowing to about 5 cm/s in the final approach, one frame of lag is about 2 mm. So pad = 2-3 cm, scale = 1.05. Because the target is 2 cm from the palm, robot padding will eat the palm's front edge at the very end, which is another reason to freeze the target (section 4).
- Time-sync FK to the depth frame timestamp, interpolating joint states. TF latency was named as the main failure condition of realtime_urdf_filter.
- Flicker fix: the FK-rendered mask is deterministic. Optionally OR it with the previous frame's mask (dilate in time by one frame).

### Gaps
- No published per-pixel accuracy (mm) figures for these self-filters were found; the papers report timing only.

## 4. Temporal strategies: freeze the target, filtering, gating, and how handover systems handle the final approach

### Takeaway
Published human-to-robot handover systems **commit to a target pose early and do not update it per frame**. They then slow down for the last few centimetres and use safety monitoring instead of fine re-localisation. Rosenberger et al. average over 5 frames, reject frames more than 7 cm from the mean, freeze the grasp pose until completion, and slow down in the last 7 cm. Combine this with a confidence-gated one-euro or constant-position Kalman filter while the hand is visible.

### Cited Findings
- Rosenberger, Cosgun, Newbury, Kwan, Ortenzi, Corke, Grafinger, RA-L 6(1) 2021: grasp point averaged over a **5-frame window**; frames **>7 cm from the mean in any direction discarded**, with a restart if too many are discarded; "Once chosen, the grasp pose stays the same until the handover is completed" (per-frame updates were infeasible because of compute and ROS latency); arm **slows significantly in the last 7 cm**. The approach is monitored by comparing current vs expected object distance and checking whether a body part comes too close to the grasp position. Human pixels are eroded with a 5 px margin. Modules run at 24-30 fps, the pipeline at 0.0625 s per image, and minimum initiation time is 0.196 s. Success was 81.9% over 13 objects x 40 trials, with a 5.8% safety stop rate. — [ar5iv 2006.01797](https://ar5iv.labs.arxiv.org/html/2006.01797); code: [github patrosAT/h2r_handovers](https://www.tuwien.at/en/mwbw/ikp/mivp/research/completed-projects/h2r-handovers)
- Yang et al. (NVIDIA, ICRA 2021 HRI Best Paper): closed-loop planning with temporally consistent grasp generation from hand and object segmentation. Grasps colliding with the hand point cloud are removed. — [arXiv 2011.08961](https://arxiv.org/abs/2011.08961v2); [NVIDIA page](https://research.nvidia.com/publication/2021-03_reactive-human-robot-handovers-arbitrary-objects.md). No explicit occlusion-handling passage was found.
- Costanzo et al. 2021 execute the grasp in closed loop with an eye-in-hand camera tracking the object, not the hand. — [Frontiers 2021](https://www.frontiersin.org/articles/10.3389/frobt.2021.672995/pdf)
- Gripper self-occlusion hides the target during approach in vision-based manipulation. — [arXiv 2603.11383](https://arxiv.org/pdf/2603.11383). In the surgical-needle handover work, open-loop grasping positioned inconsistently. — [arXiv 2112.04071](https://arxiv.org/pdf/2112.04071)
- One-euro filter (Casiez, Roussel, Vogel, CHI 2012): cutoff = mincutoff + beta x |derivative|. Tuning: set beta = 0 and mincutoff ≈ 1 Hz, lower mincutoff until jitter is gone while holding still, then raise beta to cut lag during fast motion. dcutoff is usually 1 Hz. The paper's targets were jitter < 1 mm and lag < 60 ms. — [Casiez 1€ page](https://cristal.univ-lille.fr/~casiez/1euro); [paper PDF](https://core.ac.uk/download/49919969.pdf)

### Inferences (recommended state machine)
- **TRACK** (gripper-to-hand distance > about 15 cm, and no capsule within about 5 cm of the hand ROI in the image): measure palm centre each frame (section 2), apply a one-euro filter per axis (start with mincutoff 0.5-1 Hz, beta about 0.5-1 /m, tune), and gate innovations above about 5-7 cm per frame (borrowing Rosenberger's 7 cm), plus a depth-jump gate of about 4 cm against the last accepted z.
- **LOCK** (enter when the predicted gripper-hand distance falls below about 10-15 cm, OR the robot mask overlaps the hand ROI): take the median of the last 5-10 accepted measurements as the target, then freeze it. The 10-15 cm threshold is extrapolated from Rosenberger's 7 cm slow zone plus about 5 cm of capsule padding; it is not a published number for this exact setup.
- **MONITOR while locked**: keep measuring only *unoccluded* hand or forearm pixels (outside the inflated robot mask). Do not move the target, but **abort or retreat** if a robust visible-region statistic (e.g. forearm-midpoint 3D position) drifts more than about 3 cm from its value at lock. This matches the published "monitor, don't chase" approach.
- Final approach: slow down (Rosenberger slows in the last 7 cm). Stop at about 2 cm using the frozen target, which keeps the gripper position from being driven by possibly contaminated measurements.
- Kalman alternative: a constant-velocity KF with Mahalanobis gating (chi-square 3 DOF, 99% ≈ 11.34) and measurement noise R scaled by how many valid pixels were seen. Keep only the prediction when gated. A one-euro filter plus hard gates and the lock is simpler and sufficient for a seated, mostly static hand.

### Gaps
- No handover paper was found that states a numeric "freeze distance" for a *fixed external* camera with arm occlusion. The 10-15 cm value above is a design estimate.

## 5. Depth accuracy of the Gemini 336L / stereo at 0.6-1.2 m on hands, and recommended filters

### Takeaway
The 336L is active-IR stereo (850 nm) with an IR-pass filter, spec'd at ≤0.8% RMSE at 2 m. That gives roughly ≤4-8 mm at 0.6-1.0 m if error scales about linearly or better closer in, but that scaling is an assumption. Hands are thin and mostly edges, so the errors that matter are edge and flying pixels and holes. Treat these by using interior pixels only (erosion or distance transform), the spatial filter in disparity space, and no hole filling.

### Cited Findings
- Gemini 336L: stereo, 850 nm, depth range 0.17-20 m+ (optimal 0.25-6 m), spatial precision **≤0.8% (1280x800 @ 2 m, 81% ROI)** and ≤1.6% at 4 m (64% ROI), depth FOV H90° V65°, depth up to 1280x800 @ 30 fps, depth filter "IR-Pass", RGB up to 1280x800 @ 60 fps, RGB FOV H94° V68°. — [Orbbec Gemini 336L](https://orbbec.com/products/stereo-vision-camera/gemini-336l). Some Orbbec pages give ≤1.5% @ 2 m (90% ROI), which looks like the standard Gemini 336 or an older spec. — [Orbbec store 336L](https://store.orbbec.com/products/gemini-336l); [Gemini 330 datasheet v1.6](https://download.kamami.pl/p1203693-Gemini-330-series-Datasheet-V1.6.pdf)
- Orbbec Gemini 330 best practice: depth frame → spatial filter (SpatialAdvanced / SpatialFast / SpatialModerate) → optional TemporalFilter. **Hole filling is "not recommended"** because it infers values from neighbours. NoiseRemovalFilter runs inside the SDK and can only be enabled, disabled or tuned. `depth_sensor.get_recommended_filters()` returns the device's recommended chain. FalsePositiveFilter was added for Gemini 330 in SDK v2.9.3. — [Orbbec Gemini 330 post-processing](https://doc.orbbec.com/documentation/Orbbec%20Gemini%20330%20Series%20Documentation/Use%20Depth%20Post-processing%20Blocks); [pyorbbecsdk post-processing guide](https://orbbec.github.io/pyorbbecsdk/source/4_Application_Guide/Post-processing_Filter.html); [OrbbecSDK_v2 releases](https://github.com/orbbec/OrbbecSDK_v2/releases)
- Intel's stereo post-processing guidance (applicable to any active stereo): the spatial filter is edge-preserving (smoothing switches off at detected edges) and should run in **disparity** space. The standard chain is decimation → depth→disparity → spatial → temporal → disparity→depth → hole filling. Decimation (default 2) uses only valid pixels. — [Intel RealSense Depth Post-Processing white paper](https://www.mouser.com/pdfdocs/Intel-RealSense-Depth-PostProcess.pdf); [librealsense post-processing filters](https://docs.ros.org/en/jazzy/p/librealsense2/doc/post-processing-filters.html)

### Inferences
- Stereo depth error grows with z² (disparity quantisation), so at 1 m it should be about 1/4 of the 2 m error: about 4 mm RMSE on flat textured surfaces. This is an inference from stereo geometry, not an Orbbec figure. On a hand, edge pixels dominate. A 9x9 patch at the wrist (about 1.5 cm at 1 m with a 90° FOV over 640 px; 1 px ≈ 2.2 mm at 1 m with 640 px over 90°) straddles the edge, which is why the percentile trick was needed.
- Better: erode the hand mask by 2-3 px (or use only pixels with distance-transform value ≥ 3 px) before taking depth statistics. Use the median of the interior, not a near-surface percentile. A near-surface percentile actively *selects* the robot gripper when it is in front of the hand.
- Flying-pixel removal in numpy: drop pixels whose depth differs from any 4-neighbour by more than about 2-3% of z (a local depth-gradient threshold). Or use `cv2.Sobel` on depth with a threshold proportional to z.
- Depth at 640x400 versus colour at 1280x720: hardware D2C produces depth in colour coordinates, but the effective depth resolution stays the same. Sample keypoints in the aligned map and avoid upsampling artefacts at edges (nearest-neighbour, not bilinear).
- Do not enable hole filling: it will fill the gap between the gripper and the palm with interpolated depth.
- The SDK temporal filter adds lag and smears a moving arm. Prefer filtering the extracted 3D point (one-euro) rather than the depth image.

### Gaps
- No independent measurement of Gemini 336L accuracy at 0.6-1.2 m, or on skin and thin structures, was found. Do a quick check with a flat board at 0.8 and 1.0 m.
- Default parameters of the Orbbec SpatialFast and Moderate filters for the 336L were not retrieved.

---

### Overall ranking for a 1-day build (reliability gain / effort)
1. **FK capsule containment filter on 3D points in the hand ROI** (numpy, 2-3 h): removes arm contamination deterministically and fixes flicker. Highest value. Sources: self-filter packages, §3.
2. **Lock-then-monitor state machine** with 5-frame median, 7 cm gate, freeze at about 10-15 cm, and the last-7 cm slow-down (1-2 h). Directly mirrors Rosenberger et al., §4.
3. **Interior-pixel depth (eroded mask / distance-transform core, median)** instead of the 9x9 nearest percentile (1 h), §2 and §5.
4. **Forearm-seeded depth-blob palm extraction** (2-3 h), §2.
5. **One-euro filter + gating** on the 3D point (30 min), §4.
6. **MediaPipe Hand Landmarker** on CPU via the aarch64 wheel, ROI only, used before lock (1-3 h, install risk); or the D-Robotics BPU MediaPipe TROS package (ROS 2 integration effort), §1.
