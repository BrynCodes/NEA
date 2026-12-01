from math import radians, cos
from pathlib import Path

import pygame as py

py.font.init()

SCREENSIZE = (1280, 720)
CENTER = tuple(map(lambda x: x // 2, SCREENSIZE))
ASSETSPATH = Path('Assets')
COS_VIEW = cos(radians(80))
FONT = py.font.Font(ASSETSPATH / 'BoldPixels.ttf', 50)
