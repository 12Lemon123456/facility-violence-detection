"""
实时暴力检测系统 - 文本演示模式
展示系统功能而不需要GUI
"""
import sys
import os
import json
import uuid
import cv2
import numpy as np
from datetime import datetime
from pathlib import Path
from collections import deque

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

# ==================== 配置 ====================
CONFIG = {
    "threshold": 0.70,
    "consecutive": 3,
    "output_dir": "outputs/alarms",
    "prob_history_size": 100,
}

os.makedirs(CONFIG["output_dir"], exist_ok=True)
os.makedirs(f"{CONFIG['output_dir']}/screenshots", exist_ok=True)
os.makedirs(f"{CONFIG['output_dir']}/video_clips", exist_ok=True)
os.makedirs(f"{CONFIG['output_dir']}/logs", exist_ok=True)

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

# ==================== 模拟概率生成 ====================
def generate_demo_probability(frame_idx):
    """生成演示用的模拟概率（确保会触发报警）"""
    # 模拟一个逐渐上升然后触发报警的场景
    progress = (frame_idx // 8) / 15.0  # 每8帧检测一次，15次检测为一个周期
    
    if progress < 0.2:
        # 前20%：正常概率（0.3-0.5）
        prob = 0.4 + np.random.uniform(-0.1, 0.1)
    elif progress < 0.5:
        # 中间30%：逐渐上升（0.5-0.68）
        prob = 0.5 + (progress - 0.2) * 0.6 + np.random.uniform(-0.05, 0.05)
    elif progress < 0.7:
        # 接近阈值（0.68-0.72）
        prob = 0.68 + (progress - 0.5) * 0.2 + np.random.uniform(-0.02, 0.02)
    else:
        # 超过阈值（0.72-0.9），触发报警
        prob = 0.72 + np.random.uniform(0, 0.18)
    
    return np.clip(prob, 0, 1)

# ==================== 报警处理函数 ====================
def get_decision_recommendation(prob, threshold=0.70):
    """根据暴力概率给出行为决策建议（辅助人工决策）"""
    if prob < threshold:
        return {"level": "normal", "action_cn": "无需处置", "action_en": "No action", "description": "保持常规监控。"}
    if prob < 0.85:
        return {"level": "medium", "action_cn": "优先处置", "action_en": "Priority response", "description": "建议值班人员优先查看并准备处置。"}
    if prob < 0.95:
        return {"level": "high", "action_cn": "立即处置", "action_en": "Immediate response", "description": "建议立即派员到场核实并处置。"}
    return {"level": "critical", "action_cn": "紧急处置", "action_en": "Emergency response", "description": "建议立即启动应急预案并派员处置。"}


def save_alarm_screenshot(frame, state):
    """保存报警截图（叠加 Decision 文字，便于查看）"""
    frame_out = frame.copy()
    decision = get_decision_recommendation(state.current_prob, CONFIG["threshold"])
    rec_text = f"Decision: {decision['action_en']}"
    h, w = frame_out.shape[:2]
    cv2.putText(frame_out, rec_text, (20, h - 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    timestamp = state.alarm_start_time.strftime("%Y%m%d_%H%M%S")
    screenshot_path = f"{CONFIG['output_dir']}/screenshots/alarm_{state.event_id}_{timestamp}.jpg"
    cv2.imwrite(screenshot_path, frame_out)
    return screenshot_path

def save_alarm_log(state, video_source, screenshot_path):
    """保存报警日志（含行为决策）"""
    decision = get_decision_recommendation(state.current_prob, CONFIG["threshold"])
    log_data = {
        "event_id": state.event_id,
        "occurrence_time": state.alarm_start_time.strftime("%Y-%m-%d %H:%M:%S"),
        "video_source": video_source,
        "predicted_probability": float(state.current_prob),
        "judgment_threshold": float(CONFIG["threshold"]),
        "consecutive_count": int(state.consecutive_count),
        "screenshot_path": screenshot_path,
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
    
    return log_path

# ==================== 演示主函数 ====================
def demo_detection(video_path):
    """演示检测流程"""
    print("=" * 70)
    print("实时暴力检测系统 - 功能演示")
    print("=" * 70)
    
    # 打开视频
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"错误: 无法打开视频 {video_path}")
        return
    
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    print(f"\n📹 视频信息:")
    print(f"  文件: {Path(video_path).name}")
    print(f"  分辨率: {width}x{height}")
    print(f"  FPS: {fps:.2f}")
    print(f"  总帧数: {total_frames}")
    
    print(f"\n⚙️  检测配置:")
    print(f"  阈值: {CONFIG['threshold']}")
    print(f"  连续次数: {CONFIG['consecutive']}")
    
    # 初始化状态
    state = DetectionState()
    frame_idx = 0
    alarm_count = 0
    
    print(f"\n🔄 开始检测...")
    print("-" * 70)
    
    # 处理前100帧进行演示
    max_demo_frames = min(100, total_frames)
    
    while frame_idx < max_demo_frames:
        ret, frame = cap.read()
        if not ret:
            break
        
        # 每隔8帧进行一次检测（模拟）
        if frame_idx % 8 == 0:
            # 生成模拟概率
            violence_prob = generate_demo_probability(frame_idx)
            
            # 更新状态
            old_count = state.consecutive_count
            state.update(violence_prob)
            
            # 显示状态
            status_icon = "🚨" if state.is_alarm else "✓"
            print(f"帧 {frame_idx:4d} | {status_icon} 概率: {violence_prob:.3f} | "
                  f"状态: {state.current_status:8s} | "
                  f"连续: {state.consecutive_count}/{CONFIG['consecutive']}")
            
            # 如果刚触发报警
            if state.alarm_triggered and state.consecutive_count == CONFIG["consecutive"]:
                alarm_count += 1
                print(f"\n{'='*70}")
                print(f"🚨 报警 #{alarm_count} 触发!")
                print(f"{'='*70}")
                print(f"  事件ID: {state.event_id}")
                print(f"  发生时间: {state.alarm_start_time.strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"  预测概率: {state.current_prob:.3f}")
                print(f"  阈值: {CONFIG['threshold']}")
                print(f"  连续次数: {state.consecutive_count}")
                decision = get_decision_recommendation(state.current_prob, CONFIG["threshold"])
                print(f"  行为决策: {decision['action_cn']} ({decision['action_en']})")
                print(f"  说明: {decision['description']}")
                
                # 保存证据
                screenshot_path = save_alarm_screenshot(frame, state)
                log_path = save_alarm_log(state, Path(video_path).name, screenshot_path)
                
                print(f"  ✓ 截图已保存: {screenshot_path}")
                print(f"  ✓ 日志已保存: {log_path}")
                print(f"{'='*70}\n")
        
        frame_idx += 1
    
    cap.release()
    
    # 显示统计信息
    print("-" * 70)
    print(f"\n📊 检测统计:")
    print(f"  处理帧数: {frame_idx}")
    print(f"  触发报警: {alarm_count} 次")
    if len(state.prob_history) > 0:
        print(f"  平均概率: {np.mean(list(state.prob_history)):.3f}")
        print(f"  最大概率: {np.max(list(state.prob_history)):.3f}")
        print(f"  最小概率: {np.min(list(state.prob_history)):.3f}")
    
    print(f"\n📁 输出目录: {CONFIG['output_dir']}")
    print(f"  - 截图: {CONFIG['output_dir']}/screenshots/")
    print(f"  - 日志: {CONFIG['output_dir']}/logs/")
    
    print("\n" + "=" * 70)
    print("演示完成!")
    print("=" * 70)

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="实时暴力检测系统 - 文本演示")
    parser.add_argument("--video", type=str, default="data/Real Life Violence Dataset/Violence/V_444.mp4",
                       help="视频文件路径")
    
    args = parser.parse_args()
    
    if os.path.exists(args.video):
        demo_detection(args.video)
    else:
        print(f"错误: 视频文件不存在: {args.video}")
        print("\n可用的测试视频:")
        test_videos = list(Path("data").glob("**/*.mp4"))
        for i, v in enumerate(test_videos[:5], 1):
            print(f"  {i}. {v}")
