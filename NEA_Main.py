from pygame import SYSTEM_CURSOR_CROSSHAIR

from NEA_Characters import PlayerData
from NEA_Constants import *
from NEA_states import GameState, StateManager, Shop


class Game:

    def __init__(self):
        py.mixer.pre_init(44100, -16, 2, 512)
        py.init()
        py.mixer.set_reserved(1)


        self.gameWindow = py.display.set_mode(SCREENSIZE)
        self.clock = py.time.Clock()
        self.running = True

        playerData = PlayerData(30, 'Revolver', 'Healing Spray', [], ['Sniper Rifle'])
        playerData.swap('gun', 'Sniper Rifle')
        print(f'equipped : {playerData.equippedGun}, {playerData.guns}')
        gameState = GameState(playerData)
        shopState = Shop(playerData)

        self.stateManager = StateManager('Shop')
        states = {'Game': gameState, 'Shop': shopState}
        self.stateManager.setAllStates(states)
        py.mouse.set_cursor(SYSTEM_CURSOR_CROSSHAIR)


    def run(self):
        while self.running:
            dt = min(self.clock.tick(120) / 1000, 1 / 30)
            for event in py.event.get():
                if event.type == py.QUIT:
                    self.running = False

            self.stateManager.getState().update(self.gameWindow, dt)

            py.display.set_caption(f"FPS: {str(round(self.clock.get_fps()))}")
            py.display.update()


if __name__ == '__main__':
    game = Game()
    game.run()
    py.quit()
