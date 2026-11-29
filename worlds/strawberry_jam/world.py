from collections.abc import Mapping
from typing import Any, TYPE_CHECKING

from worlds.AutoWorld import World

from . import items, locations, regions, rules, maps
from . import options as strawberry_jam_options

if TYPE_CHECKING:
    from BaseClasses import Region


class StrawberryJamWorld(World):
    """
    Strawberry Jam is a mod for the game Celeste, featuring 5 lobbies and 116 custom maps.
    """

    game = "Strawberry Jam"

    options_dataclass = strawberry_jam_options.StrawberryJamOptions
    options: strawberry_jam_options.StrawberryJamOptions

    location_name_to_id = locations.LOCATION_NAME_TO_ID
    item_name_to_id = items.item_table

    origin_region_name = "Prologue"


    full_map_data = maps.Maps()
    entrance_data = []

    def generate_early(self) -> None:
        # the only thing that we need to do here is use options to generate the available maps.
        self.full_map_data.set_enabled(self)


    def create_regions(self) -> None:
        regions_dict: dict[str, Region] = regions.create_all_regions(self)
        regions.create_and_connect_regions(self)
        locations.create_all_locations(self)


    def set_rules(self) -> None:
        rules.set_all_rules(self)


    def connect_regions(self) -> None:



    def create_items(self) -> None:
        items.create_all_items(self)


    # Our world class must also have a create_item function that can create any one of our items by name at any time.
    # We also put this in a different file, the same one that create_items is in.
    def create_item(self, name: str) -> items.StrawberryJamItem:
        return items.create_item_with_correct_classification(self, name)


    # For features such as item links and panic-method start inventory, AP may ask your world to create extra filler.
    # The way it does this is by calling get_filler_item_name.
    # For this purpose, your world *must* have at least one infinitely repeatable item (usually filler).
    # You must override this function and return this infinitely repeatable item's name.
    # In our case, we defined a function called get_random_filler_item_name for this purpose in our items.py.
    def get_filler_item_name(self) -> str:
        return items.get_random_filler_item_name(self)


    # There may be data that the game client will need to modify the behavior of the game.
    # This is what slot_data exists for. Upon every client connection, the slot's slot_data is sent to the client.
    # slot_data is just a dictionary using basic types, that will be converted to json when sent to the client.
    def fill_slot_data(self) -> Mapping[str, Any]:
        # If you need access to the player's chosen options on the client side, there is a helper for that.
        return self.options.as_dict(
            "hard_mode", "hammer", "extra_starting_chest", "confetti_explosiveness", "player_sprite"
        )
