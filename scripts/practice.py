'''
	import rosbag2_py
reader = rosbag2_py.SequentialReader()

reader.open(
rosbag2_py.StorageOptions(uri = 'experiment_A', storage_id = 'sqlite3'),
rosbag2_py.StorageOptions(input_serialization_format = 'cdr', output_serialization_format = 'cdr')
)

count = 0

while reader.has_next() and count < 5:
	topic, raw_data, timestamp = reader.read_next()
	print(f"Topic: {topic} | Raw_Data: {raw_data} Timestamp: {timestamp}")\
'''