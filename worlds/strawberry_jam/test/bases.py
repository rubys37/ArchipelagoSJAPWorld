from test.bases import WorldTestBase

from ..world import StrawberryJamWorld


class StrawberryJamTestBase(WorldTestBase):
    game = "Strawberry Jam"
    world: StrawberryJamWorld

