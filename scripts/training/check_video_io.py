import cv2
import sys

video_path = sys.argv[1]
cap = cv2.VideoCapture(video_path)

assert cap.isOpened(), f"Cannot open {video_path}"

fps = cap.get(cv2.CAP_PROP_FPS)
frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

print(f"FPS: {fps}, Frames: {frames}")

count = 0
while True:
    ret, frame = cap.read()
    if not ret:
        break
    count += 1
    if count == 1:
        print("First frame shape:", frame.shape)

cap.release()
print("Read frames:", count)
