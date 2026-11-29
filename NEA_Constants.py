from math import radians, cos
from pathlib import Path

SCREENSIZE = (1280, 720)
CENTER = tuple(map(lambda x: x // 2, SCREENSIZE))
ASSETSPATH = Path('Assets')
COS_VIEW = cos(radians(80))
