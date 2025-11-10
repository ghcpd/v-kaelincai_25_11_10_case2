import os
import random

def generate(path, size):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        chunk = b'\0' * 1024
        written = 0
        while written < size:
            to_write = min(len(chunk), size - written)
            f.write(chunk[:to_write])
            written += to_write

if __name__ == '__main__':
    generate('../data/samples/sample.bin', 1024)
