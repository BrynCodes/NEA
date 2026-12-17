from math import degrees, atan2

from pygame import Vector2 as vect

from NEA_Constants import *


class TextSprite(py.sprite.Sprite):

    def __init__(self, font: py.Font, text, colour, pos, aa=False, *groups):
        super().__init__(*groups)
        self.image = font.render(text, aa, colour, wraplength=304)
        self.rect = self.image.get_frect(topleft=pos)
        self.font = font
        self.colour = colour
        self.aa = aa

    def updateText(self, text):
        self.image = self.font.render(text, self.aa, self.colour)


class Group(py.sprite.Group):

    def __init__(self):
        super().__init__()
        self.offset = vect()
        self.halfScreenSize = CENTER
        self.bg = None
        self.char = None
        self.specialGroup = py.sprite.Group()

    def addBg(self, group):
        self.bg = group

    def addSpecial(self, *sprite):
        self.specialGroup.add(*sprite)

    def camera(self, target):
        self.offset = vect(target.rect.center) - self.halfScreenSize
        self.offset.x = round(self.offset.x)
        self.offset.y = round(self.offset.y)

    def update(self, *args, **kwargs):
        super().update(*args, **kwargs)
        for specialObject in self.specialGroup:
            specialObject.update(*args, **kwargs)

    def cDraw(self, win, target, dt, update=True):
        if update:
            self.update(dt)
        else:
            target.update(dt)
        self.camera(target)
        for bg in self.bg:
            win.blit(bg.image, bg.rect.topleft - self.offset)

        for spr in sorted(self.sprites(), key=lambda sprite: sprite.ySort):
            if spr == target:
                win.blit(spr.image, spr.onScreenPos)

            elif spr.properties == 'Invisible':
                spr.updateScreenPos(self.offset)

            else:
                win.blit(spr.image, spr.updateScreenPos(self.offset))

        target.lineOfSight.update(win)
        for specialObject in self.specialGroup:
            win.blit(specialObject.image, specialObject.updateScreenPos(self.offset))


class Bullet(py.sprite.Sprite):

    def __init__(self, groupData, direction, pos, angle, dmg, dt, frames, *groups):
        super().__init__(*groups)

        self.dt = dt
        self.direction = direction
        self.pos = pos
        self.frames = [py.transform.rotate(f, -angle) for f in frames]
        self.image = self.frames[0]
        self.rect = self.image.get_frect(center=self.pos)
        self.onScreenPos = self.image.get_frect(center=self.pos)
        self.ySort = self.rect.centery
        self.properties = []
        self.groupData = groupData
        self.hidden = False
        self.animationCount = 0
        self.dmg = dmg

    def updateScreenPos(self, offset):
        speed = 2000
        self.rect.center += self.direction * self.dt * speed
        self.onScreenPos.topleft = self.rect.topleft - offset
        return self.onScreenPos

    def offScreen(self):
        if self.onScreenPos.left < 0 or self.onScreenPos.right > SCREENSIZE[
            0] or self.onScreenPos.top < 0 or self.onScreenPos.bottom > SCREENSIZE[1]:
            return True
        return False

    def animate(self):
        self.animationCount += 8 * self.dt
        if self.animationCount >= 3.5:
            self.animationCount = 0
        self.image = self.frames[int(self.animationCount)]

    def update(self, dt):
        self.dt = dt
        self.animate()
        characterHit = py.sprite.spritecollideany(self, self.groupData.characterGroup)
        if py.sprite.spritecollideany(self, self.groupData.walls) or self.offScreen():
            self.kill()
        elif characterHit:
            characterHit.changeHealth(-self.dmg)
            self.kill()


class Gun(py.sprite.Sprite):

    def __init__(self, character, gunData, allSprites, *groups):
        super().__init__(*groups)

        self.character = character
        self.allSprites = allSprites
        self.dt = None

        self.bulletMax = gunData['bullets']
        self.fireDelay = gunData['fireDelay']
        self.dmg = gunData['damage']
        imageName = gunData['filename']

        self.bulletNum = self.bulletMax
        self.reloading = False
        self.fireTimer = 0
        self.recoilOffset = 0

        imagePath = ASSETSPATH / 'Guns'
        sfxPath = ASSETSPATH / 'SFX'

        self.unrotatedImage = py.image.load(imagePath / imageName).convert_alpha()
        self.image = self.unrotatedImage.copy()
        self.ogImage = self.unrotatedImage.copy()
        self.bulletFrames = [py.image.load(imagePath / 'Bullet' / f'Bullet_{i}.png').convert_alpha() for i in
                             range(4)]

        self.reloadChannel = py.mixer.Channel(0)
        self.reloadSound = py.mixer.Sound(sfxPath / 'reload.wav')
        self.reloadSound.set_volume(0.2)
        self.gunShotSound = py.mixer.Sound(sfxPath / 'gunshot.wav')

        self.angle = 0
        self.direction = vect(60, 0)
        self.pos = self.character.onScreenPos.center + vect(60, 0)
        self.rect = self.image.get_frect(center=self.pos)
        self.onScreenPos = self.image.get_frect(center=self.pos)
        self.ySort = 10000
        self.properties = []

    def updateScreenPos(self, offset):
        kick = -self.direction.normalize() * self.recoilOffset
        self.onScreenPos.center = self.character.onScreenPos.center + self.direction + kick
        return self.onScreenPos

    def rotateToTarget(self, target):
        self.direction = vect()
        self.ogImage = self.unrotatedImage.copy()
        tempVect = vect(target) - vect(self.character.onScreenPos.center)
        self.angle = degrees(atan2(tempVect.y, tempVect.x))
        self.direction.from_polar((60, self.angle))

        if self.angle > 90 or self.angle < -90:
            self.ogImage = py.transform.flip(self.ogImage, False, True)
        self.ogImage = py.transform.rotate(self.ogImage, -self.angle)
        self.image = self.ogImage.copy()
        self.rect.size = self.ogImage.get_size()
        self.onScreenPos.size = self.ogImage.get_size()

    def fire(self, groupData):
        if self.reloading:
            return
        if self.bulletNum == 0:
            self.reload()
            return
        if self.fireTimer > 0:
            return
        self.gunShotSound.play()
        self.fireTimer = self.fireDelay
        if self.character is groupData.player:
            groupData.noisePos = vect(self.character.rect.center)
            groupData.noiseID += 1

        tempVect = vect()
        tempVect.from_polar((76, self.angle))
        Bullet(groupData, self.direction.normalize(), tempVect + self.character.rect.center, self.angle, self.dmg,
               self.dt,
               self.bulletFrames, self.allSprites)
        self.recoil()
        self.bulletNum -= 1

    def reload(self):
        if self.reloading or self.bulletMax == self.bulletNum:
            return
        self.reloadChannel.play(self.reloadSound)
        self.reloading = True

    def recoil(self):
        self.recoilOffset = min(self.recoilOffset + 8, 16)

    def update(self, dt):
        self.dt = dt
        if self.fireTimer > 0:
            self.fireTimer = max(0, self.fireTimer - dt)
        if self.reloading and not self.reloadChannel.get_busy():
            self.reloading = False
            self.bulletNum = self.bulletMax

        if self.recoilOffset:
            self.recoilOffset *= 0.5 ** (dt / 0.04)
            if self.recoilOffset < 0.05:
                self.recoilOffset = 0


class Tile(py.sprite.Sprite):

    def __init__(self, pos, image, *groups, **extra):
        super().__init__(*groups)
        self.ogImage = image.copy()
        self.image = image
        self.properties = extra.setdefault('properties', None)
        self.rect = self.image.get_frect(topleft=pos)
        self.hitbox = self.rect.copy()
        self.ySort = self.rect.centery - extra.setdefault('overlapOffset', 0)
        self.onScreenPos = self.image.get_frect(topleft=pos)
        self.hidden = False

    def updateScreenPos(self, offset):
        self.onScreenPos.topleft = self.rect.topleft - offset
        return self.onScreenPos


class CollisionTile(Tile):

    def __init__(self, pos, image, *groups, **extra):
        super().__init__(pos, image, *groups, **extra)
        xhitBox = extra.setdefault('xHitBox', 0.05)
        yhitBox = extra.setdefault('yHitBox', 0.5)
        self.hitbox = self.rect.inflate(self.rect.width * -xhitBox, self.rect.height * -yhitBox)
