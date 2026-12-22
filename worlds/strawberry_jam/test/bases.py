from test.bases import WorldTestBase

from ..world import StrawberryJamWorld


class StrawberryJamTestBase(WorldTestBase):
    game = "Celeste: Strawberry Jam"
    world: StrawberryJamWorld

