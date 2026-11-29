"""
audio.py - music and sound effects for SEVENFOLD.

    audio = AudioManager(sfx_dir, music_dir)
    audio.play("confirm")                 # sound effect by name
    audio.play("boss_hit", delay=0.1)     # ...started 0.1 s from now
    audio.play_music("menu")              # crossfades from whatever is playing
    audio.update(dt)                      # call once per frame
    audio.toggle_mute()

Files are found by name, ignoring case and stray spaces ("Select .wav" and
"select.wav" both work), so renaming a file does not break the game.
If there is no sound device, or a file is missing, every call quietly does
nothing instead of crashing.
"""
import os

import pygame

# logical name -> file name without extension (lower case, stripped)
SFX_FILES = {
    "select": "select",          # menu hover/navigation, card select
    "confirm": "confirm",        # menu confirm, play, buy, use item
    "boss_hit": "boss hit",      # you damage the boss
    "hurt": "hit damage 1",      # the boss damages you
    "drink": "drinking",         # chalice
    "victory": "victory",        # a sin is defeated
}
MUSIC_FILES = {
    "menu": "menu music",
    "game": "game music",
}
SFX_EXT = (".wav", ".ogg", ".mp3")
MUSIC_EXT = (".ogg", ".mp3", ".wav")


def _index(folder, exts):
    found = {}
    try:
        names = os.listdir(folder)
    except OSError:
        return found
    for name in names:
        stem, ext = os.path.splitext(name)
        if ext.lower() in exts:
            found[stem.strip().lower()] = os.path.join(folder, name)
    return found


class AudioManager:
    FADE_OUT = 0.35   # seconds to fade the old track out
    FADE_IN = 0.80    # seconds to fade the new track in

    def __init__(self, sfx_dir, music_dir, music_volume=0.45, sfx_volume=0.85):
        self.enabled = False
        self.muted = False
        self.music_volume = music_volume
        self.sfx_volume = sfx_volume
        self.sounds = {}
        self.music_paths = {}
        self.current = None       # track that is actually loaded/playing
        self.wanted = None        # track we are fading towards
        self.fade = 0.0           # 0..1 multiplier applied to the music volume
        self._queue = []          # [seconds_left, name, volume]

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 2, 512)
            pygame.mixer.set_num_channels(16)
            self.enabled = True
        except pygame.error as exc:
            print("audio disabled:", exc)
            return

        sfx_index = _index(sfx_dir, SFX_EXT)
        for key, stem in SFX_FILES.items():
            path = sfx_index.get(stem)
            if path:
                try:
                    self.sounds[key] = pygame.mixer.Sound(path)
                except pygame.error as exc:
                    print("could not load sound", path, exc)
        music_index = _index(music_dir, MUSIC_EXT)
        for key, stem in MUSIC_FILES.items():
            if stem in music_index:
                self.music_paths[key] = music_index[stem]

    # -- sound effects ---------------------------------------------------------
    def play(self, name, volume=1.0, delay=0.0):
        if not self.enabled:
            return
        if delay > 0:
            self._queue.append([delay, name, volume])
            return
        sound = self.sounds.get(name)
        if sound is None or self.muted:
            return
        sound.set_volume(max(0.0, min(1.0, volume * self.sfx_volume)))
        sound.play()

    # -- music -------------------------------------------------------------------
    def play_music(self, name):
        """Fade to another track (None fades the music out)."""
        self.wanted = name

    def toggle_mute(self):
        self.muted = not self.muted
        if self.enabled and self.muted:
            pygame.mixer.stop()
        return self.muted

    def _start_track(self, name):
        path = self.music_paths.get(name)
        self.current = name
        self.fade = 0.0
        if path:
            try:
                pygame.mixer.music.load(path)
                pygame.mixer.music.set_volume(0.0)
                pygame.mixer.music.play(-1)
            except pygame.error as exc:
                print("could not play music", path, exc)

    def update(self, dt):
        if not self.enabled:
            return
        if self._queue:
            for item in self._queue:
                item[0] -= dt
            due = [i for i in self._queue if i[0] <= 0]
            self._queue = [i for i in self._queue if i[0] > 0]
            for _, name, volume in due:
                self.play(name, volume)

        if self.current != self.wanted:
            if self.current is None:
                self._start_track(self.wanted)
            else:
                self.fade -= dt / self.FADE_OUT
                if self.fade <= 0.0:
                    self.fade = 0.0
                    pygame.mixer.music.stop()
                    self.current = None
                    if self.wanted is not None:
                        self._start_track(self.wanted)
        else:
            self.fade = min(1.0, self.fade + dt / self.FADE_IN)

        if self.current is not None and pygame.mixer.music.get_busy():
            vol = 0.0 if self.muted else self.music_volume * self.fade
            pygame.mixer.music.set_volume(max(0.0, min(1.0, vol)))
