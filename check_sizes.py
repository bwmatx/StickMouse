import os
from PIL import Image

def get_sizes():
    assets_path = r'e:\008 BW 2026\Mei\Software Mouse Joystick\assets\PS4'
    for f in os.listdir(assets_path):
        if f.endswith('.png'):
            try:
                img = Image.open(os.path.join(assets_path, f))
                print(f'{f}: {img.size}')
            except Exception as e:
                print(f'{f}: Error {e}')

if __name__ == '__main__':
    get_sizes()
