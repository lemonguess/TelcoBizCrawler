import os
import time
import json
import multiprocessing
from multiprocessing import Manager, Lock
from concurrent.futures import ProcessPoolExecutor, Future


class TaskManager:
    def __init__(self, config_file):
        self.config = self.read_config(config_file)
        self.input_list = self.config.get("input_list", [])
        self.concurrency = self.config.get("concurrency", 5)
        self.index = 0
        self.total = len(self.input_list)
        self.manager = Manager()
        self.paused = self.manager.Value('b', False)  # 控制暂停/恢复
        self.lock = Lock()
        self.executor = ProcessPoolExecutor(max_workers=self.concurrency)
        self.futures = []  # 用于存储进程

    def read_config(self, config_file):
        """从配置文件中读取配置"""
        with open(config_file, 'r') as file:
            return json.load(file)

    def single_task(self, task):
        """模拟处理任务的函数"""
        print(f"Processing {task}")
        time.sleep(1)  # 模拟任务的处理时间

    def add_task(self, task):
        """将任务添加到线程池中"""
        future = self.executor.submit(self.single_task, task)
        self.futures.append(future)

    def check_and_add_tasks(self):
        """检查任务进程的状态，并根据并发数量添加任务"""
        while self.index < self.total:
            with self.lock:
                if self.paused.value:
                    time.sleep(0.1)
                    continue

                # 如果有空闲进程，则继续添加任务
                available_slots = self.concurrency - len(self.futures)
                if available_slots > 0:
                    # 按可用插槽数量补充任务
                    tasks_to_add = self.input_list[self.index:self.index + available_slots]
                    for task in tasks_to_add:
                        self.add_task(task)
                    self.index += len(tasks_to_add)

            # 等待当前任务完成并补充新任务
            time.sleep(0.1)

    def wait_for_completion(self):
        """等待所有任务完成"""
        while self.futures:
            for future in self.futures[:]:
                if future.done():
                    self.futures.remove(future)
                else:
                    time.sleep(0.1)

    def pause(self):
        """暂停任务"""
        with self.lock:
            self.paused.value = True
        print("Task paused.")

    def resume(self):
        """恢复任务"""
        with self.lock:
            self.paused.value = False
        print("Task resumed.")

    def run(self):
        """启动任务管理器"""
        task_thread = multiprocessing.Process(target=self.check_and_add_tasks)
        task_thread.start()

        # 等待任务完成
        self.wait_for_completion()

        # 等待任务线程结束
        task_thread.join()


if __name__ == '__main__':
    # 假设配置文件内容如下:
    config = {
        "concurrency": 5,
        "input_list": [f"Task{i}" for i in range(1, 21)]  # 模拟任务输入
    }

    # 保存配置文件（用于演示）
    with open('config.json', 'w') as f:
        json.dump(config, f)

    # 创建并运行 TaskManager
    manager = TaskManager('config.json')
    manager.run()

    # 模拟暂停和恢复
    time.sleep(5)
    manager.pause()
    time.sleep(5)
    manager.resume()
