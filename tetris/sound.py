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
        self.track = None
        self.channel = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.set_num_channels(16)
            # Dành riêng kênh 0 cho nhạc, các hiệu ứng dùng những kênh còn lại.
            pygame.mixer.set_reserved(1)
            self.channel = pygame.mixer.Channel(0)
            for name, volume in VOLUMES.items():
                self.sounds[name] = pygame.mixer.Sound(os.path.join(FOLDER, name + '.wav'))
                self.sounds[name].set_volume(volume)
            self.track = pygame.mixer.Sound(os.path.join(FOLDER, 'music.wav'))
            self.track.set_volume(MUSIC_VOLUME)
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
        if self.track is None or state == self.state:
            return
        if state == 'stop':
            self.channel.stop()
        elif state == 'pause':
            # Bật lại âm thanh khi đang tạm dừng: chờ chơi tiếp mới phát.
            if self.state == 'stop':
                return
            self.channel.pause()
        elif self.state == 'pause':
            self.channel.unpause()
        else:
            self.channel.play(self.track, loops=-1)
        self.state = state
