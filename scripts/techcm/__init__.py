"""TechCM Creative Studio: offline Python toolkit for YouTube 2D animation (16:9 1080p/4K & 9:16 Shorts).

Styles: water, documentary (board + vintage), stickman, empire (+ geo), and motion (explainers & data-viz).
"""
from .core import *  # noqa: F401,F403
from .core import cairo, np  # noqa: F401
from .captions import Captions, export_srt  # noqa: F401
from .film import Film  # noqa: F401
from .timing import Timing  # noqa: F401
