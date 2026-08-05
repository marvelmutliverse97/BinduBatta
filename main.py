import cv2
import mediapipe as mp
import pyautogui
import math
import time
from pycaw.pycaw import AudioUtilities

# ============================================================
# SETTINGS
# ============================================================

PINCH_THRESHOLD = 35
DRAG_THRESHOLD = 0.5
RIGHT_CLICK_COOLDOWN = 1.0
MOUSE_SMOOTHING = 0.3
CONTROL_BOX_MARGIN = 100
SAFE_SCREEN_MARGIN = 10
VOLUME_MIN_DISTANCE = 40
VOLUME_MAX_DISTANCE = 180
SCROLL_SENSITIVITY = 0.35
EDGE_ZONE = 100
EDGE_SCROLL_SPEED = 2

# ============================================================
# SCREEN
# ============================================================

screen_width, screen_height = pyautogui.size()

# ============================================================
# VOLUME
# ============================================================

devices = AudioUtilities.GetSpeakers()
volume = devices.EndpointVolume
min_volume, max_volume, _ = volume.GetVolumeRange()

# ============================================================
# CAMERA
# ============================================================

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

# ============================================================
# MEDIAPIPE
# ============================================================

BaseOptions = mp.tasks.BaseOptions
VisionRunningMode = mp.tasks.vision.RunningMode
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions

options = HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path="hand_landmarker.task"),
    running_mode=VisionRunningMode.VIDEO,
    num_hands=1,
    min_hand_detection_confidence=0.7,
    min_hand_presence_confidence=0.7,
    min_tracking_confidence=0.7
)

# ============================================================
# STATE
# ============================================================

smooth_x = 0
smooth_y = 0
pinch_start_time = None
dragging = False
last_right_click_time = 0
previous_scroll_y = None
paused = False
frame_timestamp_ms = 0

# ============================================================
# DISTANCE
# ============================================================

def distance(point1, point2):
    return math.hypot(point1[0] - point2[0], point1[1] - point2[1])

# ============================================================
# DRAW HAND
# ============================================================

def draw_hand(frame, landmarks):
    connections = [
        (0,1),(1,2),(2,3),(3,4),
        (0,5),(5,6),(6,7),(7,8),
        (5,9),(9,10),(10,11),(11,12),
        (9,13),(13,14),(14,15),(15,16),
        (13,17),(17,18),(18,19),(19,20),
        (0,17)
    ]
    for start,end in connections:
        cv2.line(frame, landmarks[start], landmarks[end], (0,255,0), 2)
    for point in landmarks:
        cv2.circle(frame, point, 5, (0,255,0), -1)

# ============================================================
# MAIN
# ============================================================

with HandLandmarker.create_from_options(options) as landmarker:
    while True:
        success, frame = cap.read()
        if not success:
            print("Camera frame failed")
            break

        frame = cv2.flip(frame, 1)
        frame_height, frame_width, _ = frame.shape

        # Control box
        box_left, box_right = CONTROL_BOX_MARGIN, frame_width - CONTROL_BOX_MARGIN
        box_top, box_bottom = CONTROL_BOX_MARGIN, frame_height - CONTROL_BOX_MARGIN
        cv2.rectangle(frame, (box_left, box_top), (box_right, box_bottom), (255,255,255), 2)

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        frame_timestamp_ms += 33
        result = landmarker.detect_for_video(mp_image, frame_timestamp_ms)

        status = "NO HAND"

        if result.hand_landmarks and not paused:
            hand = result.hand_landmarks[0]
            landmarks = [(int(p.x*frame_width), int(p.y*frame_height)) for p in hand]
            draw_hand(frame, landmarks)

            thumb_tip, index_tip, middle_tip, ring_tip, pinky_tip = landmarks[4], landmarks[8], landmarks[12], landmarks[16], landmarks[20]
            index_pip, middle_pip, ring_pip, pinky_pip = landmarks[6], landmarks[10], landmarks[14], landmarks[18]

            index_up = index_tip[1] < index_pip[1]
            middle_up = middle_tip[1] < middle_pip[1]
            ring_up = ring_tip[1] < ring_pip[1]
            pinky_up = pinky_tip[1] < pinky_pip[1]

            thumb_index_distance = distance(thumb_tip, index_tip)
            thumb_middle_distance = distance(thumb_tip, middle_tip)
            is_pinching = thumb_index_distance < PINCH_THRESHOLD
            now = time.time()

            # Gesture definitions
            right_click = index_up and middle_up and ring_up and not pinky_up and thumb_index_distance > 60
            scroll = index_up and middle_up and not ring_up and not pinky_up and thumb_index_distance > 50
            volume_gesture = not index_up and middle_up and not ring_up and not pinky_up
            mouse_gesture = index_up and not middle_up and not ring_up and not pinky_up

            # =================================================
            # RIGHT CLICK
            # =================================================
            if right_click:
                if (now - last_right_click_time) > RIGHT_CLICK_COOLDOWN:
                    pyautogui.rightClick()
                    last_right_click_time = now
                status = "RIGHT CLICK"

            # =================================================
            # SCROLL
            # =================================================
            elif scroll:
                current_y = middle_tip[1]
                if previous_scroll_y is not None:
                    movement = previous_scroll_y - current_y
                    scroll_amount = int(movement * SCROLL_SENSITIVITY)
                    if abs(scroll_amount) >= 1:
                        pyautogui.scroll(scroll_amount)
                previous_scroll_y = current_y
                if current_y < EDGE_ZONE:
                    pyautogui.scroll(EDGE_SCROLL_SPEED)
                    status = "AUTO SCROLL UP"
                elif current_y > (frame_height - EDGE_ZONE):
                    pyautogui.scroll(-EDGE_SCROLL_SPEED)
                    status = "AUTO SCROLL DOWN"
                else:
                    status = "SCROLLING"
            else:
                previous_scroll_y = None

            # =================================================
            # VOLUME
            # =================================================
            if volume_gesture:
                distance_value = max(VOLUME_MIN_DISTANCE, min(thumb_middle_distance, VOLUME_MAX_DISTANCE))
                volume_percent = (distance_value - VOLUME_MIN_DISTANCE) / (VOLUME_MAX_DISTANCE - VOLUME_MIN_DISTANCE)
                volume_level = min_volume + volume_percent * (max_volume - min_volume)
                volume.SetMasterVolumeLevel(volume_level, None)
                percent = int(volume_percent * 100)
                cv2.putText(frame, f"Volume: {percent}%", (30,100), cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,255), 2)
                status = "VOLUME"

            # =================================================
            # SCREENSHOT
            # Thumb + Pinky raised, others folded
            # =================================================
            screenshot_gesture = (not index_up and not middle_up and not ring_up and pinky_up and thumb_index_distance > 50)
            if screenshot_gesture:
                filename = f"screenshot_{int(time.time())}.png"
                pyautogui.screenshot(filename)
                status = f"SCREENSHOT SAVED: {filename}"

            # =================================================
            # PINCH CLICK / DRAG
            # =================================================
            if not right_click and not scroll and not volume_gesture and not screenshot_gesture:
                if is_pinching:
                    if pinch_start_time is None:
                        pinch_start_time = now
                    pinch_duration = now - pinch_start_time
                    if pinch_duration >= DRAG_THRESHOLD:
                        if not dragging:
                            pyautogui.mouseDown()
                            dragging = True
                        status = "DRAGGING"
                    else:
                        status = "PINCH"
                else:
                    if dragging:
                        pyautogui.mouseUp()
                        dragging = False
                    elif pinch_start_time is not None:
                        pinch_duration = now - pinch_start_time
                        if pinch_duration < DRAG_THRESHOLD:
                            pyautogui.click()
                            status = "LEFT CLICK"
                    pinch_start_time = None
            else:
                if dragging:
                    pyautogui.mouseUp()
                    dragging = False
                pinch_start_time = None

            # =================================================
            # MOUSE MOVEMENT
            # =================================================
            if mouse_gesture:
                index_x = max(box_left, min(index_tip[0], box_right))
                index_y = max(box_top, min(index_tip[1], box_bottom))
                safe_width = screen_width - 2*SAFE_SCREEN_MARGIN
                safe_height = screen_height - 2*SAFE_SCREEN_MARGIN
                target_x = int((index_x - box_left) * safe_width / (box_right - box_left)) + SAFE_SCREEN_MARGIN
                target_y = int((index_y - box_top) * safe_height / (box_bottom - box_top)) + SAFE_SCREEN_MARGIN

                target_x = max(SAFE_SCREEN_MARGIN, min(target_x, screen_width - SAFE_SCREEN_MARGIN))
                target_y = max(SAFE_SCREEN_MARGIN, min(target_y, screen_height - SAFE_SCREEN_MARGIN))

                smooth_x = smooth_x + (target_x - smooth_x) * MOUSE_SMOOTHING
                smooth_y = smooth_y + (target_y - smooth_y) * MOUSE_SMOOTHING

                pyautogui.moveTo(int(smooth_x), int(smooth_y))
                status = "MOUSE"

            # =================================================
            # STATUS DISPLAY
            # =================================================
            cv2.putText(frame, f"MODE: {status}", (30, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

        else:
            if paused:
                status = "PAUSED"
            else:
                status = "NO HAND"

            if dragging:
                pyautogui.mouseUp()
                dragging = False

            pinch_start_time = None
            previous_scroll_y = None

            cv2.putText(frame, f"MODE: {status}", (30, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

        # ====================================================
        # HELP TEXT
        # ====================================================
        cv2.putText(frame, "P = Pause | Q = Quit",
                    (30, frame_height - 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                    (255, 255, 255), 2)

        # ====================================================
        # SHOW WINDOW
        # ====================================================
        cv2.imshow("Hand Motion Control", frame)

        # ====================================================
        # KEYBOARD
        # ====================================================
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        elif key == ord("p"):
            paused = not paused
            if paused and dragging:
                pyautogui.mouseUp()
                dragging = False

# ============================================================
# CLEANUP
# ============================================================
if dragging:
    pyautogui.mouseUp()

cap.release()
cv2.destroyAllWindows()
