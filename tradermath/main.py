import time
from threading import Condition, Thread, current_thread

cond_var = Condition()


class MyThread(Thread):
    def __init__(self, name: str, start: int, end: int):
        super().__init__()
        self.name = name
        self.start_num = start
        self.end_num = end

    def run(self):
        while self.start_num < self.end_num:
            self.start_num = self.start_num + 1
            print(self.start_num)


def regular_thread_task():
    while True:
        print("{0} executing".format(current_thread().name))
        time.sleep(1)


def count(f, to):
    while f < to:
        f += 1
        print(f)


def main():
    # t1 = MyThread("thread-1", 1, 100)
    # t2 = MyThread("thread-1", 101, 200)
    # t1.start()
    # t2.start()
    t = Thread(target=regular_thread_task, daemon=True)
    t.start()
    time.sleep(3)


if __name__ == "__main__":
    t = Thread(target=regular_thread_task, daemon=True)
    t.start()
    time.sleep(3)
