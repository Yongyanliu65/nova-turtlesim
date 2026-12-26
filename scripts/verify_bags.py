import sys
import numpy as np
import rosbag2_py

TOPICS = [
    '/turtle1/pose',
    '/turtle2/pose',
    '/turtle1/cmd_vel',
    '/turtle2/cmd_vel',
]

MAX_MEAN_DIFF_MS = 10.0    # 平均间隔误差上限
MAX_SINGLE_DIFF_MS = 100.0 # 单次最大间隔抖动上限

def read_bag_messages(bag_path, topics):
    """按 topic 分组读取所有消息，返回 {topic: [(timestamp_ns, raw_bytes), ...]}"""
    storage_options = rosbag2_py.StorageOptions(uri=bag_path, storage_id='sqlite3')
    converter_options = rosbag2_py.ConverterOptions(
        input_serialization_format='cdr',
        output_serialization_format='cdr',
    )
    reader = rosbag2_py.SequentialReader()
    reader.open(storage_options, converter_options)

    data = {t: [] for t in topics}
    while reader.has_next():
        topic, raw_data, timestamp_ns = reader.read_next()
        if topic in data:
            data[topic].append((timestamp_ns, bytes(raw_data)))
    for t in data:
        data[t].sort(key=lambda x: x[0])
    return data

def check_content_and_order(msgs_a, msgs_b):
    """检验所有消息的内容（含重复次数）与原始录制 100% 一致"""
    if len(msgs_a) != len(msgs_b):
        return False, abs(len(msgs_a) - len(msgs_b))
    bytes_a = sorted(m[1] for m in msgs_a)
    bytes_b = sorted(m[1] for m in msgs_b)
    mismatches = sum(1 for a, b in zip(bytes_a, bytes_b) if a != b)
    return (mismatches == 0), mismatches

def verify(bag_a_path, bag_b_path):
    print(f"正在读取原始录制: {bag_a_path} ...")
    bag_a = read_bag_messages(bag_a_path, TOPICS)
    print(f"正在读取回放录制: {bag_b_path} ...\n")
    bag_b = read_bag_messages(bag_b_path, TOPICS)

    header = f"{'Topic':<20} | {'Count (A/B)':<13} | {'Content & Order':<15} | {'Δt Mean Diff':<13} | {'Δt Max Diff':<12} | {'Result'}"
    print(header)
    print("-" * len(header))

    overall_pass = True

    for topic in TOPICS:
        msgs_a = bag_a[topic]
        msgs_b = bag_b[topic]
        count_a, count_b = len(msgs_a), len(msgs_b)

        # 1. 检查消息数量
        count_ok = (count_a == count_b)

        # 2 & 3. 检查消息内容完整一致
        content_order_ok, mismatches = check_content_and_order(msgs_a, msgs_b)

        # 4. 检查相对时间间隔 Δt 是否合理
        min_len = min(count_a, count_b)
        if min_len >= 2:
            ts_a = np.array([m[0] for m in msgs_a[:min_len]], dtype=np.int64)
            ts_b = np.array([m[0] for m in msgs_b[:min_len]], dtype=np.int64)

            dt_a_ms = np.diff(ts_a) / 1e6
            dt_b_ms = np.diff(ts_b) / 1e6

            dt_diff_ms = np.abs(dt_a_ms - dt_b_ms)
            mean_diff = float(np.mean(dt_diff_ms))
            max_diff = float(np.max(dt_diff_ms))

            timing_ok = (mean_diff <= MAX_MEAN_DIFF_MS) and (max_diff <= MAX_SINGLE_DIFF_MS)
            mean_str = f"{mean_diff:.2f} ms"
            max_str = f"{max_diff:.2f} ms"
        else:
            timing_ok = count_ok
            mean_str = "N/A"
            max_str = "N/A"

        topic_pass = count_ok and content_order_ok and timing_ok
        if not topic_pass:
            overall_pass = False

        status_content = "MATCH" if content_order_ok else f"DIFF ({mismatches})"
        result_str = "PASS" if topic_pass else "FAIL"

        print(
            f"{topic:<20} | {f'{count_a}/{count_b}':<13} | {status_content:<15} | "
            f"{mean_str:<13} | {max_str:<12} | {result_str}"
        )

    print("\n" + ("=" * 40))
    print(f"最终验证结论: {'ALL PASS (全部通过)' if overall_pass else 'FAILED (存在异常，请检查上方细节)'}")
    print("=" * 40)

if __name__ == '__main__':
    path_a = sys.argv[1] if len(sys.argv) > 1 else 'experiment_A'
    path_b = sys.argv[2] if len(sys.argv) > 2 else 'experiment_B'
    verify(path_a, path_b)
