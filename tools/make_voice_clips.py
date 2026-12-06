#!/usr/bin/env python3
"""Generate the coach's voice clips (natural macOS voice) for the live page, which plays them as normal audio
(reliable in Chrome after one click, unlike browser speech synthesis).

  python3 tools/make_voice_clips.py [--voice Samantha]     # on the Mac (uses `say` + `afconvert`)
Writes tools/live_assets/voice/<key>.m4a and manifest.json [{key, pattern, text}]; the page matches each instruction
or event against `pattern` (case-insensitive regex) and plays the first matching clip; no match -> browser speech.
"""
import argparse
import json
import os
import subprocess
import tempfile

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "live_assets", "voice")

# (key, regex matched against the instruction/event text, spoken text). Order matters: first match wins.
PHRASES = [
    ("reach_go", r"REACH and touch", "Reach, and touch the gripper."),
    ("wrist_lap", r"wrist in your lap", "Good. Keep your wrist in your lap."),
    ("hands_back_room", r"arm moves back to give you room", "Hands in your lap. The arm moves back to give you room."),
    ("hands_center", r"center pose to check the camera", "Hands in your lap. The arm moves to its center to check the camera."),
    ("hands_visible", r"so the camera can see both", "Hands in your lap, and keep them still, so the camera can see both."),
    ("hands_moment", r"Hands in your lap for a moment", "Hands in your lap for a moment."),
    ("reach_measure", r"^Reach your", "Reach your hand toward the gripper, as far as is comfortable, then back to your lap."),
    ("not_seen", r"did not see the reach", "I did not see the reach. Please reach toward the gripper."),
    ("face_arm", r"face the arm and keep still", "Please face the arm, and keep still for a moment."),
    ("hand_back", r"move your hand back", "Please move your hand back to your lap."),
    ("rest_hand", r"Please rest your", "Please rest your hand on your lap, where the camera can see it."),
    ("sit_down", r"sit down in the chair", "Please sit down in the chair, facing the arm."),
    ("turn_chair", r"Turn the chair", "Please turn the chair, to face the arm."),
    ("chair_back", r"chair back|too close|cm back", "Please move the chair back from the arm, a little."),
    ("chair_closer", r"closer", "Please move the chair a little closer to the arm."),
    ("good_position", r"Good position", "Good position."),
    ("sit_chair", r"sit in the chair", "Please sit in the chair, facing the arm, with both hands in your lap."),
    ("preparing", r"Preparing your targets", "Preparing your targets."),
    ("put_hands", r"Put both hands in your lap", "Put both hands in your lap."),
    ("rest_break", r"short rest - hands in your lap", "Take a short rest. Hands in your lap for ten seconds."),
    ("complete", r"Session complete", "Session complete. Well done!"),
    ("personal_best", r"personal best", "New personal best!"),
    ("level_up", r"Level up", "Level up! The targets move further out."),
    ("unlocked", r"Unlocked", "A new direction is unlocked."),
    ("dont_lift", r"don't lift it", "Relax your shoulder. Don't lift it while you reach."),
    ("dont_lean", r"don't lean", "Don't lean forward. Sit back, and reach with your arm."),
    ("sit_back", r"Sit back", "Sit back, and reach with your arm."),
    ("relax_shoulder", r"Relax your shoulder", "Relax your shoulder. Reach without lifting it."),
    ("quality_rest", r"quality dropped", "Let's take a short rest, then easier targets."),
    ("baseline_done", r"Baseline done", "Your starting reach is measured."),
    ("voice_test", r"^voice test$", "This is the coach voice. Reach, and touch the gripper."),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", default="Samantha")
    ap.add_argument("--rate", type=int, default=170)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    manifest = []
    with tempfile.TemporaryDirectory() as tmp:
        for key, pattern, text in PHRASES:
            aiff = os.path.join(tmp, key + ".aiff")
            subprocess.run(["say", "-v", a.voice, "-r", str(a.rate), "-o", aiff, text], check=True)
            subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "64000", aiff,
                            os.path.join(OUT, key + ".m4a")], check=True)
            manifest.append({"key": key, "pattern": pattern, "text": text})
    with open(os.path.join(OUT, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print(f"{len(manifest)} clips -> {OUT}")


if __name__ == "__main__":
    main()
