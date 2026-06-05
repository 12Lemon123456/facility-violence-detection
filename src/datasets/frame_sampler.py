import os
import sys
import cv2
import numpy as np
from contextlib import contextmanager


@contextmanager
def _suppress_stderr():
    """抑制 FFmpeg/h264 解码警告（mb_type too large, error while decoding MB 等）"""
    stderr_fd = sys.stderr.fileno()
    try:
        with open(os.devnull, "wb") as devnull:
            old_stderr = os.dup(stderr_fd)
            os.dup2(devnull.fileno(), stderr_fd)
            try:
                yield
            finally:
                os.dup2(old_stderr, stderr_fd)
                os.close(old_stderr)
    except (AttributeError, OSError):
        yield


def _to_rgb_frame(frame, resize):
    """确保帧为 (resize, resize, 3) RGB，兼容灰度/损坏帧"""
    if frame is None or frame.size == 0:
        return None
    if len(frame.shape) == 2:
        frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
    frame = cv2.resize(frame, (resize, resize))
    if frame.shape[-1] != 3:
        frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)[:, :, :3]
    return frame[:, :, ::-1].astype(np.uint8)  # BGR -> RGB


def sample_frames(video_path, num_frames=32, resize=224):
    with _suppress_stderr():
        cap = cv2.VideoCapture(video_path)
        assert cap.isOpened(), f"Cannot open {video_path}"

        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        idxs = np.linspace(0, max(total - 1, 0), num_frames).astype(int)

        frames = []
        for i in range(total):
            ret, frame = cap.read()
            if not ret:
                break
            if i in idxs:
                rgb = _to_rgb_frame(frame, resize)
                if rgb is not None and rgb.shape == (resize, resize, 3):
                    frames.append(rgb)

        cap.release()

    # padding：空列表或异常帧时用零填充，保证 np.stack 成功
    fallback = np.zeros((resize, resize, 3), dtype=np.uint8)
    while len(frames) < num_frames:
        frames.append(frames[-1] if frames else fallback)

    try:
        frames = np.stack(frames)  # (T, H, W, C)
    except ValueError:
        # 极少数视频导致 frame 形状不一致时，返回零张量避免训练中断
        frames = np.zeros((num_frames, resize, resize, 3), dtype=np.uint8)
    frames = frames / 255.0
    return frames
