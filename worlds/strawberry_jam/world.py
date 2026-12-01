from collections.abc import Mapping
from typing import Any, TYPE_CHECKING

from worlds.AutoWorld import World

from . import items, locations, regions, rules, maps
from . import options as strawberry_jam_options

if TYPE_CHECKING:
    from BaseClasses import Region
    from .maps import MapData
    from .regions import MapEntranceData
    from .locations import LocationData
    from .items import ItemData



class StrawberryJamWorld(World):
    """
    Strawberry Jam is a mod for the game Celeste, featuring 5 lobbies and 116 custom maps.
    """

    game = "Strawberry Jam"

    options_dataclass = strawberry_jam_options.StrawberryJamOptions
    options: strawberry_jam_options.StrawberryJamOptions

    location_name_to_id = {i.name: i.world_id for i in locations.location_table.values()}
    item_name_to_id = {i.name: i.world_id for i in items.item_table.values()}

    origin_region_name = "Prologue"


    full_map_data = maps.Maps()
    map_entrance_data: dict["MapData", "MapEntranceData"]
    required_hearts_dict: dict["MapData", int]
    added_locations: dict[str, "LocationData"]
    added_items: dict[str, "ItemData"]
    added_events: dict[str, list[str]]

    def generate_early(self) -> None:
        # i know this is bad but like, writing more code will come later. ill just code something that works right now.
        self.full_map_data.set_enabled(self)
        strawberry_jam_options.OptionsHelper.check_options(self)
        self.full_map_data.set_enabled(self)

        # now we can set required hearts with enabled map data created
        self.required_hearts_dict = rules.set_required_hearts(self)


    def create_regions(self) -> None:
        regions.create_all_regions(self)
        regions.connect_initial_regions(self)
        self.map_entrance_data = regions.connect_maps_vanilla(self)
        self.added_locations = locations.create_regular_locations(self)
        self.added_events = locations.create_events(self)


    def create_items(self) -> None:
        self.added_items = items.create_all_items(self)


    def set_rules(self) -> None:
        rules.set_all_rules(self)


    def connect_entrances(self) -> None:
        if self.options.map_rando.value <= self.options.map_rando.option_none:
            return
        map_entrance_data = list(self.map_entrance_data.values())
        regions.er_handler(self, map_entrance_data)


    def pre_fill(self) -> None:
        # this only sets required hearts at vanilla locations if enabled.
        if self.options.randomize_required_hearts:
            pass
        pass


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
            "randomize_vanilla_items", "goal_condition", "goal_heartside", "cat_sanity", "gym_sanity", "silver_sanity"
        )
