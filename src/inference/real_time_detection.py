"""
实时暴力检测系统
功能：
1. 播放视频并实时显示暴力概率
2. 显示概率曲线变化
3. 连续3次超过阈值时触发报警
4. 界面显示红色报警提示
5. 生成报警截图和日志
6. 保存报警视频片段
"""
import sys
import os
import json
import uuid
import cv2
import torch
import numpy as np
from datetime import datetime
from pathlib import Path
from collections import deque
import matplotlib.pyplot as plt
from matplotlib.backends.backend_agg import FigureCanvasAgg

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from src.models.simple_cnn import SimpleVideoCNN
from src.datasets.frame_sampler import sample_frames

# ==================== 配置 ====================
CONFIG = {
    "model_path": "models/violence_cnnpool_best.pt",
    "config_path": "models/config.json",
    "threshold": 0.70,  # 默认阈值
    "consecutive": 3,  # 连续次数
    "num_frames": 32,  # 采样帧数
    "resize": 224,  # 图像尺寸
    "window_size": 32,  # 滑窗大小
    "stride": 8,  # 滑窗步长
    "device": "cuda" if torch.cuda.is_available() else "cpu",
    "output_dir": "outputs/alarms",  # 报警输出目录
    "prob_history_size": 100,  # 概率历史记录大小
    "video_clip_duration": 5,  # 报警视频片段时长（秒）
}

# ==================== 创建输出目录 ====================
os.makedirs(CONFIG["output_dir"], exist_ok=True)
os.makedirs(f"{CONFIG['output_dir']}/screenshots", exist_ok=True)
os.makedirs(f"{CONFIG['output_dir']}/video_clips", exist_ok=True)
os.makedirs(f"{CONFIG['output_dir']}/logs", exist_ok=True)

# ==================== 加载配置 ====================
if os.path.exists(CONFIG["config_path"]):
    with open(CONFIG["config_path"], "r") as f:
        user_config = json.load(f)
        CONFIG["threshold"] = user_config.get("threshold", CONFIG["threshold"])
        CONFIG["consecutive"] = user_config.get("consecutive", CONFIG["consecutive"])

print(f"配置加载完成:")
print(f"  阈值: {CONFIG['threshold']}")
print(f"  连续次数: {CONFIG['consecutive']}")

# ==================== 加载模型 ====================
print("\n加载模型...")
checkpoint = torch.load(CONFIG["model_path"], map_location=CONFIG["device"])
model = SimpleVideoCNN().to(CONFIG["device"])
model.load_state_dict(checkpoint["model_state_dict"])
model.eval()
print(f"✓ 模型加载完成 (设备: {CONFIG['device']})")

# ==================== 状态管理 ====================
class DetectionState:
    def __init__(self):
        self.prob_history = deque(maxlen=CONFIG["prob_history_size"])
        self.consecutive_count = 0
        self.is_alarm = False
        self.alarm_triggered = False
        self.current_prob = 0.0
        self.current_status = "Normal"
        self.event_id = None
        self.alarm_start_time = None
        
    def update(self, prob):
        """更新检测状态"""
        self.current_prob = prob
        self.prob_history.append(prob)

        # 检查是否超过阈值
        if prob >= CONFIG["threshold"]:
            self.consecutive_count += 1
            if self.consecutive_count >= CONFIG["consecutive"]:
                if not self.alarm_triggered:
                    self.trigger_alarm()
                self.is_alarm = True
                self.current_status = "Violence"
            else:
                self.current_status = "Normal"
        else:
            self.consecutive_count = 0
            self.is_alarm = False
            self.alarm_triggered = False
            self.current_status = "Normal"
            self.event_id = None
            self.alarm_start_time = None
    
    def trigger_alarm(self):
        """触发报警"""
        self.alarm_triggered = True
        self.event_id = str(uuid.uuid4())
        self.alarm_start_time = datetime.now()
        print(f"\n🚨 报警触发! 事件ID: {self.event_id}")


# ==================== 行为决策（辅助人工决策） ====================
def get_decision_recommendation(prob, threshold=0.70):
    """
    根据暴力概率给出行为决策建议，供人工参考。
    返回: dict(level, action_cn, action_en, description)
    """
    if prob < threshold:
        return {
            "level": "normal",
            "action_cn": "无需处置",
            "action_en": "No action",
            "description": "当前未检测到暴力行为，保持常规监控。",
        }
    if prob < 0.85:
        return {
            "level": "medium",
            "action_cn": "优先处置",
            "action_en": "Priority response",
            "description": "检测到疑似暴力，建议值班人员优先查看画面并准备处置。",
        }
    if prob < 0.95:
        return {
            "level": "high",
            "action_cn": "立即处置",
            "action_en": "Immediate response",
            "description": "暴力概率较高，建议立即派员到场核实并处置。",
        }
    return {
        "level": "critical",
        "action_cn": "紧急处置",
        "action_en": "Emergency response",
        "description": "暴力概率很高，建议立即启动应急预案并派员处置。",
    }


# ==================== 可视化函数 ====================
def draw_overlay(frame, state, video_source="CAM 01"):
    """在帧上绘制叠加信息"""
    h, w = frame.shape[:2]
    
    # 创建半透明背景
    overlay = frame.copy()
    
    # 绘制信息区域背景
    cv2.rectangle(overlay, (10, 10), (w - 10, 150), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
    
    # 字体设置
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.7
    thickness = 2
    
    # 视频来源和概率
    prob_text = f"[{video_source}] Violence Prob: {state.current_prob:.2f}"
    cv2.putText(frame, prob_text, (20, 40), font, font_scale, (255, 255, 255), thickness)
    
    # 状态（Normal / Violence）
    if state.is_alarm:
        status_text = f"Status: ALERT !!!"
        color = (0, 0, 255)  # 红色
    else:
        status_text = f"Status: {state.current_status}"
        color = (0, 255, 0)  # 绿色
    cv2.putText(frame, status_text, (20, 70), font, font_scale, color, thickness)
    
    # 连续计数
    count_text = f"Consecutive: {state.consecutive_count}/{CONFIG['consecutive']}"
    cv2.putText(frame, count_text, (20, 100), font, font_scale, (255, 255, 255), thickness)
    
    # 阈值信息
    threshold_text = f"Threshold: {CONFIG['threshold']:.2f}"
    cv2.putText(frame, threshold_text, (20, 130), font, 0.5, (200, 200, 200), 1)
    
    # 如果报警，绘制红色边框、警告文字及行为决策建议
    if state.is_alarm:
        cv2.rectangle(frame, (0, 0), (w-1, h-1), (0, 0, 255), 5)
        alert_text = "!!! ALARM !!!"
        text_size = cv2.getTextSize(alert_text, font, 1.5, 3)[0]
        text_x = (w - text_size[0]) // 2
        text_y = h - 50
        cv2.putText(frame, alert_text, (text_x, text_y), font, 1.5, (0, 0, 255), 3)
        # 显示行为决策建议（辅助人工决策，界面用英文避免乱码）
        decision = get_decision_recommendation(state.current_prob, CONFIG["threshold"])
        rec_text = f"Decision: {decision['action_en']}"
        cv2.putText(frame, rec_text, (20, h - 25), font, 0.6, (0, 255, 255), 2)
    
    return frame

def create_probability_curve(state, width=400, height=200):
    """创建概率曲线图"""
    if len(state.prob_history) < 2:
        return None
    
    fig, ax = plt.subplots(figsize=(width/100, height/100), dpi=100)
    ax.plot(list(state.prob_history), 'b-', linewidth=2, label='Violence Prob')
    ax.axhline(y=CONFIG["threshold"], color='r', linestyle='--', linewidth=2, label=f'Threshold ({CONFIG["threshold"]})')
    ax.set_ylim(0, 1)
    ax.set_xlabel('Time')
    ax.set_ylabel('Probability')
    ax.set_title('Violence Probability Curve')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    canvas = FigureCanvasAgg(fig)
    canvas.draw()
    buf = canvas.buffer_rgba()
    curve_img = np.asarray(buf)[:, :, :3]  # 移除alpha通道
    curve_img = cv2.cvtColor(curve_img, cv2.COLOR_RGB2BGR)
    plt.close(fig)
    
    return curve_img

# ==================== 报警处理函数 ====================
def save_alarm_screenshot(frame, state):
    """保存报警截图"""
    timestamp = state.alarm_start_time.strftime("%Y%m%d_%H%M%S")
    screenshot_path = f"{CONFIG['output_dir']}/screenshots/alarm_{state.event_id}_{timestamp}.jpg"
    cv2.imwrite(screenshot_path, frame)
    print(f"  ✓ 截图已保存: {screenshot_path}")
    return screenshot_path

def save_alarm_video_clip(frame_buffer, state, cap):
    """保存报警视频片段（使用帧缓冲区）"""
    timestamp = state.alarm_start_time.strftime("%Y%m%d_%H%M%S")
    clip_path = f"{CONFIG['output_dir']}/video_clips/alarm_{state.event_id}_{timestamp}.mp4"
    
    if not frame_buffer:
        print(f"  ⚠ 帧缓冲区为空，跳过视频片段保存")
        return None
    
    # 获取视频参数
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 30.0  # 默认FPS
    
    height, width = frame_buffer[0].shape[:2]
    
    # 创建视频写入器
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(clip_path, fourcc, fps, (width, height))
    
    # 写入帧缓冲区中的所有帧
    for frame in frame_buffer:
        if frame is not None:
            out.write(frame)
    
    out.release()
    print(f"  ✓ 视频片段已保存: {clip_path} ({len(frame_buffer)} 帧)")
    return clip_path

def save_alarm_log(state, video_source, screenshot_path, video_clip_path):
    """保存报警日志（含行为决策建议）"""
    decision = get_decision_recommendation(state.current_prob, CONFIG["threshold"])
    log_data = {
        "event_id": state.event_id,
        "occurrence_time": state.alarm_start_time.strftime("%Y-%m-%d %H:%M:%S"),
        "video_source": video_source,
        "predicted_probability": float(state.current_prob),
        "judgment_threshold": float(CONFIG["threshold"]),
        "consecutive_count": int(state.consecutive_count),
        "screenshot_path": screenshot_path,
        "video_clip_path": video_clip_path,
        "behavior_decision": {
            "level": decision["level"],
            "action_cn": decision["action_cn"],
            "action_en": decision["action_en"],
            "description": decision["description"],
        },
    }
    
    log_path = f"{CONFIG['output_dir']}/logs/alarm_{state.event_id}.json"
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(log_data, f, indent=2, ensure_ascii=False)
    
    print(f"  ✓ 日志已保存: {log_path}")
    return log_path

# ==================== 实时检测主函数 ====================
def detect_realtime(video_path, camera_id=None):
    """实时检测主函数"""
    # 打开视频
    if camera_id is not None:
        cap = cv2.VideoCapture(camera_id)
        video_source = f"CAM {camera_id:02d}"
    else:
        cap = cv2.VideoCapture(video_path)
        video_source = Path(video_path).name
    
    if not cap.isOpened():
        print(f"错误: 无法打开视频源 {video_path if video_path else camera_id}")
        return
    
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    print(f"\n视频信息:")
    print(f"  来源: {video_source}")
    print(f"  分辨率: {width}x{height}")
    print(f"  FPS: {fps}")
    print(f"  总帧数: {total_frames}")
    
    # 初始化状态
    state = DetectionState()
    frame_buffer = deque(maxlen=int(CONFIG["video_clip_duration"] * fps) if fps > 0 else 150)
    frame_idx = 0
    
    # 创建窗口
    window_name = "Real-time Violence Detection"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    
    print("\n开始实时检测... (按 'q' 退出)")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # 保存帧到缓冲区（用于视频片段保存）
        frame_buffer.append(frame.copy())
        
        # 用于检测的帧窗口
        detection_window = list(frame_buffer)[-CONFIG["window_size"]:] if len(frame_buffer) >= CONFIG["window_size"] else list(frame_buffer)
        
        # 每隔stride帧进行一次检测
        if len(detection_window) == CONFIG["window_size"] and frame_idx % CONFIG["stride"] == 0:
            # 采样帧
            sampled_frames = []
            indices = np.linspace(0, len(detection_window) - 1, CONFIG["num_frames"]).astype(int)
            for idx in indices:
                resized_frame = cv2.resize(detection_window[idx], (CONFIG["resize"], CONFIG["resize"]))
                rgb_frame = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB)
                sampled_frames.append(rgb_frame)
            
            # 预处理
            frames_array = np.stack(sampled_frames) / 255.0
            frames_tensor = torch.tensor(frames_array).permute(0, 3, 1, 2).float()
            frames_tensor = frames_tensor.unsqueeze(0).to(CONFIG["device"])
            
            # 推理
            with torch.no_grad():
                out = model(frames_tensor)
                probs = torch.softmax(out, dim=1)
                violence_prob = probs[0, 1].item()
            
            # 更新状态
            state.update(violence_prob)
            
            # 如果刚触发报警，保存带叠加的截图（含左下角 Decision 文字）和证据
            if state.alarm_triggered and state.consecutive_count == CONFIG["consecutive"]:
                frame_with_overlay = draw_overlay(frame.copy(), state, video_source)
                screenshot_path = save_alarm_screenshot(frame_with_overlay, state)
                video_clip_path = save_alarm_video_clip(list(frame_buffer), state, cap)
                save_alarm_log(state, video_source, screenshot_path, video_clip_path)
        
        # 绘制叠加信息（含左下角 Decision 提示）
        display_frame = draw_overlay(frame.copy(), state, video_source)
        
        # 创建概率曲线
        curve_img = create_probability_curve(state)
        if curve_img is not None:
            h_curve, w_curve = curve_img.shape[:2]
            h_frame, w_frame = display_frame.shape[:2]
            # 将曲线放在右下角
            y_start = h_frame - h_curve - 10
            x_start = w_frame - w_curve - 10
            display_frame[y_start:y_start+h_curve, x_start:x_start+w_curve] = curve_img
        
        # 显示
        cv2.imshow(window_name, display_frame)
        
        # 按键处理
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        
        frame_idx += 1
    
    cap.release()
    cv2.destroyAllWindows()
    print("\n检测完成!")

# ==================== 主程序入口 ====================
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="实时暴力检测系统")
    parser.add_argument("--video", type=str, help="视频文件路径")
    parser.add_argument("--camera", type=int, help="摄像头ID (0, 1, 2...)")
    
    args = parser.parse_args()
    
    if args.video:
        detect_realtime(args.video)
    elif args.camera is not None:
        detect_realtime(None, camera_id=args.camera)
    else:
        # 默认使用测试视频
        test_videos = list(Path("data").glob("**/*.mp4"))
        if test_videos:
            print(f"使用默认测试视频: {test_videos[0]}")
            detect_realtime(str(test_videos[0]))
        else:
            print("请指定视频文件 (--video) 或摄像头 (--camera)")
            parser.print_help()
