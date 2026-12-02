from math import cos, pi, sin

import pygame as py


def drawPie(surface, rect, angle):
    angle %= pi * 2
    points = [rect.center]
    numPoints = max(10, int(angle * 30))
    for i in range(numPoints + 1):
        polygonAngle = pi / 2 + angle * i / numPoints
        points.append((rect.centerx + 10 * cos(polygonAngle), rect.centery - 10 * sin(polygonAngle)))
        if len(points) > 2:
            py.draw.polygon(surface, 'white', points)


py.init()
win = py.display.set_mode((1000, 1000))
clock = py.Clock()
running = True

rect = win.get_rect()

fill_speed = 30
angle = 0
x = 0
secs = 1

while running:
    dt = min(clock.tick(120) / 1000, 1 / 30)

    for event in py.event.get():
        if event.type == py.QUIT:
            running = False

    win.fill((26, 26, 26))

    angle += (2 / fill_speed) * dt * pi
    drawPie(win, rect, angle)

    py.display.set_caption(f"FPS: {str(round(clock.get_fps()))}")
    py.display.update()

py.quit()
