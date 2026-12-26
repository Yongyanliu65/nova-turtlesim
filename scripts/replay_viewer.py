#!/usr/bin/env python3
"""Read-only display of the historical pose topics published during replay."""
from collections import deque
import math
from queue import Empty, SimpleQueue
import threading
import tkinter as tk

import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
from turtlesim.msg import Pose

SIZE = 480
WORLD = 11.09
COLORS = ("#53c5e8", "#ffba68")


def pixel(x, y):
    return x / WORLD * SIZE, (1 - y / WORLD) * SIZE


class ReplayViewer(Node):
    def __init__(self, queue):
        super().__init__("replay_viewer")
        qos = QoSProfile(
            history=HistoryPolicy.KEEP_ALL, depth=0,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.VOLATILE,
        )
        self.subs = [
            self.create_subscription(
                Pose, f"/turtle{i+1}/pose",
                lambda msg, idx=i: queue.put((idx, msg.x, msg.y, msg.theta)), qos
            ) for i in range(2)
        ]


def main():
    rclpy.init()
    queue = SimpleQueue()
    node = ReplayViewer(queue)
    root = tk.Tk()
    root.title("ROS 2 Replay - historical poses (read-only)")
    root.configure(bg="#192b40")
    status = tk.Label(root, text="Waiting for playback...", bg="#192b40", fg="white")
    status.pack(pady=8)
    canvas = tk.Canvas(root, width=SIZE, height=SIZE, bg="#214578", highlightthickness=0)
    canvas.pack(padx=12, pady=(0, 12))
    traces = [deque(maxlen=1600), deque(maxlen=1600)]
    latest = [None, None]
    counts = [0, 0]

    def draw():
        for _ in range(5000):
            try:
                idx, x, y, theta = queue.get_nowait()
            except Empty:
                break
            traces[idx].append(pixel(x, y))
            latest[idx] = x, y, theta
            counts[idx] += 1
        canvas.delete("all")
        for i, (trace, pose) in enumerate(zip(traces, latest)):
            color = COLORS[i]
            if len(trace) > 1:
                canvas.create_line(*[v for pt in trace for v in pt], fill=color, width=2)
            if pose is None:
                continue
            x, y = pixel(*pose[:2])
            angle = pose[2]
            canvas.create_oval(x-9, y-9, x+9, y+9, fill=color, outline="white")
            canvas.create_line(x, y, x+18*math.cos(angle), y-18*math.sin(angle),
                               fill="white", width=3, arrow=tk.LAST)
            canvas.create_text(x, y-18, text=f"Turtle {i+1}", fill="white")
        status.config(text=f"Historical pose messages received: T1 {counts[0]} | T2 {counts[1]}")
        root.after(50, draw)

    def spin():
        try:
            rclpy.spin(node)
        except ExternalShutdownException:
            pass

    thread = threading.Thread(target=spin, daemon=True)
    thread.start()
    try:
        draw()
        root.mainloop()
    finally:
        if rclpy.ok():
            rclpy.shutdown()
        thread.join(timeout=2)
        node.destroy_node()


if __name__ == "__main__":
    main()
