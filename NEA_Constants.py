from pathlib import Path

import pygame as py

py.font.init()

SCREENSIZE = (1280, 720)
CENTER = tuple(map(lambda x: x // 2, SCREENSIZE))
ASSETSPATH = Path('Assets')
FONT = py.font.Font(ASSETSPATH / 'BoldPixels.ttf', 50)
