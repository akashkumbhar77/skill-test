import os

# Also covers pytest run directly, without the Makefile.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
