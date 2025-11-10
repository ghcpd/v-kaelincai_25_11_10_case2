import os
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / 'data'
DATA_DIR.mkdir(parents=True, exist_ok=True)


def make_file(name: str, size_bytes: int):
    path = DATA_DIR / name
    with open(path, 'wb') as f:
        written = 0
        chunk = b'b' * 1024
        while written < size_bytes:
            to_write = min(len(chunk), size_bytes - written)
            f.write(chunk[:to_write])
            written += to_write
    return str(path)

if __name__ == '__main__':
    make_file('small.bin', 100000)
