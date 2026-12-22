from BaseClasses import Tutorial
from worlds.AutoWorld import WebWorld

from .options import option_groups


class StrawberryJamWebWorld(WebWorld):
    game = "Celeste: Strawberry Jam"
    option_groups = option_groups