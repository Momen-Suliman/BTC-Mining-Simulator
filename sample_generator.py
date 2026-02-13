'''
CS 3700 - Networking & Distributed Computing - Fall 2025
Instructor: Thyago Mota
Student: Momen Suliman
Description: Project 3 - Hashing
'''

import random

def generate_input(filename, num_tasks, zeros):
    print(f"Generating {num_tasks} tasks with {zeros} zeros...")
    with open(filename, 'w') as f:
        for _ in range(num_tasks):
            length = random.randint(10, 32)
            data = [str(random.randint(0, 255)) for _ in range(length)]
            f.write(f"{' '.join(data)}, {zeros}\n")
    print(f"Done! Saved to {filename}")

if __name__ == "__main__":
    OUTPUT_FILE = "data/input.txt" 
    NUM_TASKS = 50
    DIFFICULTY = 24

    generate_input(OUTPUT_FILE, NUM_TASKS, DIFFICULTY)

#AI usage: AI was used to create this sample_generator.py file to generate hefty input data for testing the bitcoin mining simulation.