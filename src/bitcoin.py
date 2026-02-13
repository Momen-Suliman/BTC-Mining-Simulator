'''
CS 3700 - Networking & Distributed Computing - Fall 2025
Instructor: Thyago Mota
Student(s): Momen Suliman
Description: Project 3 - Bitcoin Simulation
'''

import time
import sys
import stomp
import json
import threading
import hashlib
import random

STUDENT_ID      = 'mmoham14'
TASKS_TOPIC     = f'/topic/bitcoin/{STUDENT_ID}_tasks'
SOLUTIONS_TOPIC = f'/topic/bitcoin/{STUDENT_ID}_solutions'
BROKER_ENDPOINT = 'cs3700c.msudenver.edu'
BROKER_PORT     = 61613
BROKER_USER     = 'admin'
BROKER_PASSWD   = 'admin'

semaphore = threading.Semaphore(1)
solution_found = False
tasks = []

def load_tasks(file_name): 
    with open(file_name, 'rt') as f: 
        local_tasks = []
        for line in f: 
            line = line.strip()
            if not line: continue
            data = line.split(',')
            task = {}
            task['data'] = [int(value) for value in data[0].split()]
            task['zeros'] = int(data[1])
            local_tasks.append(task)
        print(f'{len(local_tasks)} tasks loaded!')
        return list(reversed(local_tasks))

def save_solution(file_name, solution): 
    with open(file_name, 'at') as f: 
        for value in solution['data']:
            f.write(f'{value} ')
        f.write(f", {solution['zeros']}, ")
        for value in solution['nonce']:
            f.write(f'{value} ')
        f.write('\n')

def is_solved(task, digest): 
    num_bytes = task['zeros'] // 8
    
    for i in range(num_bytes):
        if digest[i] != 0:
            return False 
    return True

def mine(conn, id, task):
    print(f'-> working on {task}')
    global solution_found
    
    while not solution_found: 
        nonce = [random.randint(0, 255) for _ in range(4)]
        task_data = bytearray(task['data'] + nonce)
        digest = hashlib.md5(task_data).digest()
        
        if is_solved(task, digest):
            semaphore.acquire()
            if not solution_found:
                solution_found = True
                solution = {
                    'task': task,
                    'nonce': nonce
                }
                print(f'*** Solution found by {id}: {solution} ***')
                conn.send(body=json.dumps(solution), destination=SOLUTIONS_TOPIC)
            semaphore.release()
            break

class TasksListener(stomp.ConnectionListener):

    def __init__(self, conn, id): 
        super().__init__()
        self.conn = conn
        self.id = id

    def on_message(self, frame):
        task = json.loads(frame.body)
        print(f'Miner {self.id} received task: {task}')

        semaphore.acquire()
        global solution_found
        solution_found = False
        semaphore.release()

        mining_thread = threading.Thread(target=mine, args=(self.conn, self.id, task))
        mining_thread.start()

class SolutionsListener(stomp.ConnectionListener):
    def __init__(self, conn, role): 
        super().__init__()
        self.conn = conn
        self.role = role
        self.expecting_solution_for = None

    def on_message(self, frame):
        solution = json.loads(frame.body)
        task = solution['task']
        nonce = solution['nonce']
        
        if self.role == 'm':
            if self.expecting_solution_for is None:
                return
            
            if task['data'] != self.expecting_solution_for['data']:
                return

            solution_to_save = {
                'data': task['data'],
                'zeros': task['zeros'],
                'nonce': nonce
            }
            save_solution('data/output.txt', solution_to_save)
            print(f'Solution received: {solution}')

            self.expecting_solution_for = None

            if tasks:
                next_task = tasks.pop()
                self.expecting_solution_for = next_task
                print(f'Publishing next task: {next_task}')
                self.conn.send(body=json.dumps(next_task), destination=TASKS_TOPIC)
            else:
                print('All tasks completed!')
                
        elif self.role == 'b':
            semaphore.acquire()
            global solution_found
            was_already_found = solution_found
            solution_found = True
            semaphore.release()

            if not was_already_found:
                print(f'Solution found by another miner: {solution}')

    def set_current_task(self, task):
        """Called when a new task is published"""
        self.expecting_solution_for = task

if __name__ == '__main__':

    if len(sys.argv) not in [2, 3]: 
        print(f'Use {sys.argv[0]} m|b id, where m=main, b=bitcoin miner, and id identifies the miner')
        sys.exit(1)
    role = sys.argv[1].lower()
    if role not in ['m', 'b']:
        print('Unkown role!')
        sys.exit(1)
    print(f"Role is {'main' if role == 'm' else 'bitcoin miner'}")
    id = 'main'
    if role == 'b':
        id = f'miner #{sys.argv[2]}'
    print(f'Id is {id}')

    conn_tasks = stomp.Connection([(BROKER_ENDPOINT, BROKER_PORT)]) 
    conn_solutions = stomp.Connection([(BROKER_ENDPOINT, BROKER_PORT)]) 
    print('Trying to connect to message broker...')
    try:
        conn_tasks.connect(BROKER_USER, BROKER_PASSWD, wait=True)
        conn_solutions.connect(BROKER_USER, BROKER_PASSWD, wait=True)
        print('Success!')
    except Exception as e:
        print(f"Failed to connect: {e}")
        sys.exit(1)

    SolutionsListener_instance = SolutionsListener(conn_solutions, role)
    conn_solutions.set_listener('', SolutionsListener_instance)
    conn_solutions.subscribe(destination=SOLUTIONS_TOPIC, id=1, ack='auto')
    print(f'{role} subscribed to solutions topic')

    if role == 'm':
        tasks = load_tasks('data/input.txt')
        with open('data/output.txt', 'w') as f:
            f.write('')

        print('Waiting 5 seconds for miners to connect...')
        time.sleep(5)
            
        if tasks:
            first_task = tasks.pop()
            SolutionsListener_instance.set_current_task(first_task)
            conn_tasks.send(body=json.dumps(first_task), destination=TASKS_TOPIC)
            print(f'Main published first task: {first_task}')

    if role == 'b':   
        tasks_listener = TasksListener(conn_tasks, id)
        conn_tasks.set_listener('', tasks_listener)
        conn_tasks.subscribe(destination=TASKS_TOPIC, id=1, ack='auto')
        print(f'Miner {id} subscribed to tasks topic')

    while True: 
        time.sleep(1)

#AI usage: AI was used to help create a todo-list and make logical corrections and point out semaphore usage in the code. AI was used to check if test results were as expected. AI was used to create sample_generator.py file to give a beefier testing sample.