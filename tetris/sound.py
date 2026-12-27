"""Âm thanh: phát tiếng theo sự kiện của game. Không có loa thì game vẫn chạy, chỉ không có tiếng."""

import os

import pygame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # thư mục chứa main.py
FOLDER = os.path.join(ROOT, 'assets', 'sounds')
# How loud each sound is: frequent ones are quiet, rare ones are loud.
VOLUMES = {'move': .25, 'rotate': .3, 'hold': .4, 'lock': .45, 'drop': .5, 'click': .3,
           'clear1': .5, 'clear2': .55, 'clear3': .6, 'clear4': .75, 'level': .6, 'over': .6}
MUSIC_VOLUME = .3
MODES = ('On', 'No music', 'Off')


class Sound:
    def __init__(self):
        self.mode = MODES[0]
        self.state = 'stop'             # what the music is doing: 'play', 'pause' or 'stop'
        self.sounds = {}
        self.has_music = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.set_num_channels(16)
            for name, volume in VOLUMES.items():
                self.sounds[name] = pygame.mixer.Sound(os.path.join(FOLDER, name + '.wav'))
                self.sounds[name].set_volume(volume)
            pygame.mixer.music.load(os.path.join(FOLDER, 'music.wav'))
            pygame.mixer.music.set_volume(MUSIC_VOLUME)
            self.has_music = True
        except (pygame.error, OSError, NotImplementedError):
            pass                        # no sound card or a missing file: play what was loaded

    def play(self, name):
        if self.mode != 'Off' and name in self.sounds:
            self.sounds[name].play()

    def next_mode(self):
        self.mode = MODES[(MODES.index(self.mode) + 1) % len(MODES)]

    def music(self, state):
        """Called on every frame; only a change of state reaches the mixer."""
        if self.mode != 'On':
            state = 'stop'
        if state == self.state or not self.has_music:
            return
        if state == 'stop':
            pygame.mixer.music.stop()
        elif state == 'pause':
            pygame.mixer.music.pause()
        elif self.state == 'pause':
            pygame.mixer.music.unpause()
        else:
            pygame.mixer.music.play(loops=-1)
        self.state = state
