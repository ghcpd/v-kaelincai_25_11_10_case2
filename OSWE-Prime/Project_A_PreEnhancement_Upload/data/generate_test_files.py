import os
import random
import sys

OUT = os.path.join(os.path.dirname(__file__), '..', 'results')
os.makedirs(OUT, exist_ok=True)

def generate_file(name, size):
    path = os.path.join(OUT, name)
    with open(path, 'wb') as f:
        f.write(os.urandom(size))
    print('Generated', path)
    return path

if __name__ == '__main__':
    cases = [
        ('small.bin', 1024 * 10),
        ('medium.bin', 1024 * 1024 * 5),
        ('large.bin', 1024 * 1024 * 50),
        ('big.bin', 1024 * 1024 * 200)
    ]
    for name, size in cases:
        generate_file(name, size)
