from functools import lru_cache
from os import listdir
from random import randint

from pygame import Vector2 as vect
from pygame.constants import *

from NEA_Constants import *
from NEA_Sprites import Gun
from NEA_UI import HealthBar, LineOfSight


@lru_cache(maxsize=None)
def loadFrames(dirName):
    idleImages = {'N': [], 'S': [], 'E': [], 'W': []}
    walkingImages = {'N': [], 'S': [], 'E': [], 'W': []}
    deathImages = {'N': [], 'S': [], 'E': [], 'W': []}

    path = ASSETSPATH / 'Characters' / dirName
    for file in sorted(listdir(path)):
        if 'IDLE' in file:
            imageDict = idleImages
        elif 'WALKING' in file:
            imageDict = walkingImages
        elif 'DEATH' in file:
            imageDict = deathImages

        for direction, array in imageDict.items():
            if f'_{direction}_' in file:
                array.append(py.transform.scale_by(py.image.load(f'{path}/{file}').convert_alpha(), 1.2))
    return idleImages, walkingImages, deathImages


class GroupData:

    def __init__(self, allSprites, walls, seeables, unseeables, characterGroup,gameState):
        self.allSprites = allSprites
        self.walls = walls
        self.seeables = seeables
        self.unseeables = unseeables
        self.characterGroup = characterGroup
        self.gameState = gameState
        self.player = None


class Character(py.sprite.Sprite):

    def __init__(self, groupData, pos, *, dirName='', health=100, groups=()):
        super().__init__(groupData.allSprites, groupData.characterGroup, *groups)
        self.groupData = groupData
        self.facing = 'N'
        self.facingVect = vect(0, -1)
        self.animationCount = 0

        if dirName:
            self.idleImages, self.walkingImages, self.deathImages = loadFrames(dirName)
            self.image = self.idleImages[self.facing][0]
            self.animation = True
        else:
            self.image = py.Surface((64, 64), SRCALPHA)
            self.image.fill('light blue')
            self.animation = False

        self.ogImage = self.image.copy()
        self.rect: py.FRect = self.image.get_frect(center=pos)
        self.onScreenPos = self.image.get_frect(center=pos)
        self.hitBox = self.rect.inflate(-40, -40)
        self.direction = vect()
        self.dt = None
        self.ySort = self.rect.centery
        self.properties = []
        self.fullHealth = health
        self.health = health
        self.hidden = False
        self.speed = 300

        self.gun = Gun(self, groupData.allSprites, *groups)
        groupData.allSprites.addSpecial(self.gun)

    def getHealth(self, healthType):
        if healthType == 'percent':
            return self.health / self.fullHealth
        elif healthType == 'full':
            return self.fullHealth
        return self.health

    def changeHealth(self, amount):
        if self.health + amount < 0:
            self.health = 0
        elif self.health + amount > self.fullHealth:
            self.health = self.fullHealth
        else:
            self.health += amount

    def collisionCheck(self, axis):
        for wall in py.sprite.spritecollide(self, self.walls, False):
            if wall.hitbox.colliderect(self.hitBox):
                if axis == 'x':
                    if self.direction.x > 0:
                        self.hitBox.right = wall.hitbox.left
                    elif self.direction.x < 0:
                        self.hitBox.left = wall.hitbox.right
                    self.rect.centerx = self.hitBox.centerx
                elif axis == 'y':
                    if self.direction.y > 0:
                        self.hitBox.bottom = wall.hitbox.top
                    elif self.direction.y < 0:
                        self.hitBox.top = wall.hitbox.bottom
                    self.rect.centery = self.hitBox.centery

    def walk(self):
        self.rect.centerx += self.direction.x * self.speed * self.dt
        self.hitBox.centerx = self.rect.centerx
        self.collisionCheck('x')
        self.rect.centery += self.direction.y * self.speed * self.dt
        self.hitBox.centery = self.rect.centery
        self.collisionCheck('y')

    def faceTowards(self, vector):
        if abs(vector.x) >= abs(vector.y):
            if vector.x > 0:
                self.facing = 'E'
                self.facingVect = vect(1, 0)
            elif vector.x < 0:
                self.facing = 'W'
                self.facingVect = vect(-1, 0)
        else:
            if vector.y > 0:
                self.facing = 'S'
                self.facingVect = vect(0, 1)

            elif vector.y < 0:
                self.facing = 'N'
                self.facingVect = vect(0, -1)

    def updateFacing(self):
        self.faceTowards(self.direction)

    def animate(self):
        frames, rate = ((self.walkingImages[self.facing], 8) if self.direction else (self.idleImages[self.facing], 3))
        self.animationCount = (self.animationCount + rate * self.dt) % len(frames)
        self.ogImage = frames[int(self.animationCount)]

    def input(self):
        pass

    def updateScreenPos(self, offset):
        self.onScreenPos.topleft = self.rect.topleft - offset
        return self.onScreenPos

    @property
    def walls(self):
        return self.groupData.walls

    def update(self, dt):
        self.dt = dt
        self.input()
        self.walk()
        self.updateFacing()
        if self.animation:
            self.animate()
        self.ySort = self.rect.centery


class Enemy(Character):

    def __init__(self, groupData, pos, *, dirName='Enemy', health=100, groups=()):
        super().__init__(groupData, pos, dirName=dirName, health=health, groups=(groupData.unseeables, *groups))
        self.deathFrames = []
        self.wanderTarget = vect()
        self.wanderTimer = 1.5
        self.randomPoint = vect()
        self.alerted = False
        self.playerAngle = None
        self.healthBar = HealthBar(self)
        groupData.allSprites.addSpecial(self.healthBar)
        self.playerVect = vect(CENTER) - self.onScreenPos.center
        self.movementPositions = [pos]
        self.speed = 200

        self.dying = False
        self.dead = False

    def input(self):
        self.playerVect = vect(CENTER) - self.onScreenPos.center
        inRange = self.playerVect.magnitude_squared() < 300000
        inCone = (self.playerVect.length() > 0 and
                  self.facingVect.dot(self.playerVect.normalize()) > COS_VIEW)
        if inRange and (inCone or self.alerted or self.health != self.fullHealth):
            self.alerted = True
            self.targetPlayer()
        else:
            self.alerted = False
            self.wanderTarget = vect()
            self.direction = vect()

    def targetPlayer(self):
        self.gun.rotateToTarget(CENTER)
        playerDistance = self.playerVect.magnitude_squared()
        if playerDistance > 100000:
            self.wanderTarget = vect()
            self.direction = self.playerVect.normalize()
            return

        elif playerDistance < 45000:
            self.wanderTimer -= self.dt
            if self.wanderTarget and (self.wanderTarget - self.rect.center).length() <= max(4, self.speed * self.dt):
                self.wanderTarget = vect()
            if not self.wanderTarget or self.wanderTimer <= 0:
                point = vect()
                point.from_polar((randint(20, 50), randint(0, 360)))
                self.wanderTarget = self.rect.center + point
                self.wanderTimer = 1.5
            self.direction = (self.wanderTarget - self.rect.center).normalize()
        self.gun.fire(self.groupData)

    def addPos(self, pos):
        self.movementPositions.append(pos)

    def updateFacing(self):
        self.faceTowards(self.playerVect if self.alerted else self.direction)

    def startDeath(self):
        self.dying = True
        self.healthBar.kill()
        self.gun.kill()
        self.remove(self.groupData.characterGroup, self.groupData.unseeables)
        self.deathFrames = self.deathImages[self.facing]
        self.direction = vect()
        self.alerted = False
        self.animationCount = 0
        self.ySort = self.rect.centery - 100000

    def deathAnimation(self, dt):
        self.animationCount += 6 * dt
        self.image = self.deathFrames[int(self.animationCount)]
        if int(self.animationCount) >= 2:
            self.dead = True

    def update(self, dt):
        if self.dead:
            return
        if self.dying:
            self.deathAnimation(dt)
            return
        if not self.health:
            self.startDeath()
            return
        super().update(dt)


class Player(Character):

    def __init__(self, groupData, pos=(315, 315)):
        super().__init__(groupData, pos, dirName='Player')

        groupData.player = self
        self.lineOfSight = LineOfSight(groupData.seeables, groupData.unseeables)
        self.onScreenPos.center = CENTER
        # self.audioMixer = audioMixer

    def gunControls(self):
        self.gun.rotateToTarget(py.mouse.get_pos())
        if py.mouse.get_just_pressed()[0]:
            self.gun.fire(self.groupData)
        if py.key.get_just_pressed()[K_r]:
            self.gun.reload()

    def getAmmo(self, returnType):
        if returnType == 'str':
            return f'{self.gun.bulletNum}/{self.gun.bulletMax}'
        return 'x'

    def animate(self):
        super().animate()
        self.image = self.ogImage.copy()

    def input(self):
        self.gunControls()
        keys = py.key.get_pressed()
        inputDir = vect()
        if keys[K_w]:
            inputDir.y = -1
        if keys[K_s]:
            inputDir.y = 1
        if keys[K_a]:
            inputDir.x = -1
        if keys[K_d]:
            inputDir.x = 1
        if inputDir:
            inputDir.normalize_ip()
            # if not py.mixer.get_busy():
            #     self.audioMixer.playSound('footsteps')
        self.direction = inputDir

    def update(self, dt):
        if not self.health:
            self.groupData.gameState.gameOver = True
            return
        super().update(dt)
