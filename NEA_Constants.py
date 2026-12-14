from json import load
from pathlib import Path

import pygame as py

py.font.init()

SCREENSIZE = (1280, 720)
CENTER = tuple(map(lambda x: x // 2, SCREENSIZE))
ASSETSPATH = Path('Assets')
FONT = py.font.Font(ASSETSPATH / 'BoldPixels.ttf', 50)

with open('Data/guns.json', 'r') as gunJson:
    GUN_DATA = load(gunJson)

with open('Data/items.json', 'r') as itemJson:
    ITEM_DATA = load(itemJson)
