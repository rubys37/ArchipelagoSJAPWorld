from collections.abc import Mapping
from typing import Any, TYPE_CHECKING, TextIO

from worlds.AutoWorld import World

from . import items, locations, regions, rules, maps, webworld
from . import options as strawberry_jam_options

if TYPE_CHECKING:
    from BaseClasses import Region
    from entrance_rando import ERPlacementState
    from .maps import MapData
    from .items import ItemData
    from .regions import MapEntranceData
    from .locations import LocationData



class StrawberryJamWorld(World):
    """
    Strawberry Jam is a mod for the game Celeste, featuring 5 lobbies and 116 custom maps.
    """

    game = "Strawberry Jam"
    web = webworld.StrawberryJamWebWorld()

    options_dataclass = strawberry_jam_options.StrawberryJamOptions
    options: strawberry_jam_options.StrawberryJamOptions

    location_name_to_id = {i.name: i.world_id for i in locations.location_table.values()}
    item_name_to_id = {i.name: i.world_id for i in items.item_table.values()}

    origin_region_name = "Prologue"


    full_map_data = maps.Maps()
    map_entrance_data: dict["MapData", "MapEntranceData"]
    required_hearts_dict: dict["MapData", int]
    added_items: dict[str, "ItemData"]
    added_locations: dict[str, "LocationData"]
    added_events: dict[str, list[str]]
    er_placements: dict["MapData", "MapData"]
    goal_maps: list["MapData"]

    def generate_early(self) -> None:
        # i know this is bad but like, writing more code will come later. ill just code something that works right now.
        self.full_map_data.set_enabled(self)
        strawberry_jam_options.OptionsHelper.check_options(self)
        self.full_map_data.set_enabled(self)

        # now we can set required hearts with enabled map data created
        self.required_hearts_dict = rules.set_required_hearts(self)

        # we can also set the goal condition
        self.goal_maps = self.full_map_data.get_goal_maps(self.options)


    def create_regions(self) -> None:
        regions.create_all_regions(self)
        regions.connect_initial_regions(self)
        self.map_entrance_data = regions.connect_maps_vanilla(self)
        self.added_locations = locations.create_regular_locations(self)
        self.added_events = locations.create_heartside_goal(self)


    def create_items(self) -> None:
        self.added_items = items.create_all_items(self)


    def set_rules(self) -> None:
        rules.set_all_rules(self)


    def connect_entrances(self) -> None:
        if self.options.map_rando.value <= self.options.map_rando.option_none:
            return
        map_entrance_data = list(self.map_entrance_data.values())
        placements = regions.er_handler(self, map_entrance_data)
        self.er_placements = regions.get_placement_dict_from_er_placement(placements, self.full_map_data.enabled_maps)


    def pre_fill(self) -> None:
        # this only sets required hearts at vanilla locations if enabled.
        if self.options.randomize_required_hearts:
            return


    def create_item(self, name: str) -> items.StrawberryJamItem:
        return items.create_item_with_correct_classification(self, name)


    def get_filler_item_name(self) -> str:
        return items.get_random_filler_item_name(self)


    def write_spoiler_header(self, spoiler_handle: TextIO) -> None:
        if self.options.map_rando.value <= self.options.map_rando.option_none:
            return
        for map_entrance, mapped_map in self.er_placements.items():
            self.multiworld.spoiler.set_entrance(map_entrance.name + " entrance", mapped_map.name, "entrance", self.player)


    # There may be data that the game client will need to modify the behavior of the game.
    # This is what slot_data exists for. Upon every client connection, the slot's slot_data is sent to the client.
    # slot_data is just a dictionary using basic types, that will be converted to json when sent to the client.
    def fill_slot_data(self) -> Mapping[str, Any]:
        # If you need access to the player's chosen options on the client side, there is a helper for that.
        slot_data: dict[str, object] = self.options.as_dict(
            "cat_sanity", "gym_sanity", "silver_sanity"
        )

        slot_data["heartside_heart_requirements"] = {
            self.full_map_data.HEARTSIDE_NAME_TO_LOBBY_NUMBER[map_data.name]: heart_number
            for map_data, heart_number in self.required_hearts_dict.items()}

        slot_data["randomized_interactables"] = (
            [i.world_id for i in items.get_added_vanilla(list(self.added_items.values()))])

        slot_data["goal_maps"] = [i.SID for i in self.goal_maps]

        allowed_map_sids = set()
        allowed_map_sids.update({i.SID for i in self.full_map_data.enabled_maps.values()})
        allowed_map_sids.update({i.SID for i in self.full_map_data.enabled_heartsides.values()})
        allowed_map_sids.update({i.SID for i in self.full_map_data.enabled_lobbies.values()})
        slot_data["allowed_maps"] = list(allowed_map_sids)

        slot_data["enabled_difficulties"] = self.full_map_data.enabled_difficulties

        if self.options.map_rando.value >= self.options.map_rando.option_none:
            slot_data["placement_state"] = {i.SID: j.SID for i, j in self.er_placements.items()}

        return slot_data
