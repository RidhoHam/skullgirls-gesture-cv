# Models

MediaPipe 0.10.31+ no longer exposes `mp.solutions.hands`, so this project uses the modern **MediaPipe Tasks HandLandmarker** backend when needed.

The program will auto-download this file on first run when internet is available:

`hand_landmarker.task`

Manual download URL:

`https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task`

Save it here:

`models/hand_landmarker.task`
