from collections.abc import Mapping
from typing import Any, TYPE_CHECKING, TextIO

from worlds.AutoWorld import World

from . import items, locations, regions, rules, maps, webworld
from . import options as strawberry_jam_options

if TYPE_CHECKING:
    from BaseClasses import Optional, MultiWorld
    from Options import Option
    from .maps import MapData
    from .items import SJItemData, StrawberryJamItem
    from .regions import MapEntranceData
    from .locations import SJLocationData




class StrawberryJamWorld(World):
    """
    Strawberry Jam is a mod for the game Celeste, featuring 5 lobbies and 116 custom maps.
    """

    game = "Celeste: Strawberry Jam"
    web = webworld.StrawberryJamWebWorld()

    options_dataclass = strawberry_jam_options.StrawberryJamOptions
    options: strawberry_jam_options.StrawberryJamOptions

    location_name_to_id = {i.name: i.world_id for i in locations.location_table.values()}
    item_name_to_id = {i.name: i.world_id for i in items.item_table.values()}

    location_name_groups = locations.get_location_groups()
    item_name_groups = items.get_item_groups()

    origin_region_name = "Prologue"


    full_map_data: maps.Maps = maps.Maps()
    map_entrance_data: dict["MapData", "MapEntranceData"]
    required_hearts_dict: dict[str, int]
    added_items: dict[str, "SJItemData"]
    added_locations: dict[str, "SJLocationData"]
    added_events: dict[str, list[str]]
    er_placement_pairings: list[tuple[str, str]]
    goal_maps: list["MapData"]

    ut_can_gen_without_yaml = True
    @staticmethod
    def interpret_slot_data(slot_data: dict[str, Any]) -> dict[str, Any]:
        # Trigger a regen in UT
        return slot_data


    def __init__(self, multiworld: "MultiWorld", player: int):
        super(StrawberryJamWorld, self).__init__(multiworld, player)
        self.map_entrance_data = dict()
        self.required_hearts_dict = dict()
        self.added_items = dict()
        self.added_locations = dict()
        self.added_events = dict()
        self.er_placement_pairings = list()
        self.goal_maps = list()


    def generate_early(self) -> None:
        # UNIVERSAL TRACKER SUPPORT
        # we would like Universal Tracker to have yamlless support, which means we must trigger a regen on connect.
        # we do that with interpret_slot_data as a static method above.
        # this means that randomization will be shared given the same options
        # we now must set options from slot_data on re_gen_passthrough
        # copypasted from UT docs
        re_gen_passthrough = getattr(self.multiworld, "re_gen_passthrough", {})
        if re_gen_passthrough and self.game in re_gen_passthrough:
            slot_data: dict[str, Any] = re_gen_passthrough[self.game]
            slot_options: dict[str, Any] = slot_data.get("options", {})
            for key, value in slot_options.items():
                opt: Optional[Option] = getattr(self.options, key, None)
                if opt is not None:
                    setattr(self.options, key, opt.from_any(value))

        # option checks MUST succeed before proceeding. Cycle these functions as many times as needed.
        options_check_succeeded = False
        while not options_check_succeeded:
            self.full_map_data = maps.Maps()
            self.full_map_data.set_enabled(self)
            options_check_succeeded = strawberry_jam_options.OptionsHelper.check_options(self)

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
        if self.options.place_common_items_early:
            items.set_early_items(self)


    def set_rules(self) -> None:
        rules.set_all_rules(self)


    def connect_entrances(self) -> None:
        if self.options.shuffle_maps.value <= self.options.shuffle_maps.option_none:
            return
        map_entrance_data = list(self.map_entrance_data.values())
        self.er_placement_pairings = regions.er_handler(self, map_entrance_data)


    def pre_fill(self) -> None:
        if self.options.randomize_required_hearts:
            return
        items.add_hearts_to_map_clears(self)


    def create_item(self, name: str) -> items.StrawberryJamItem:
        return items.create_item_with_correct_classification(self, name)


    def create_locations(self, name:str) -> locations.Location:
        return locations.create_location_from_name(self, name)


    def get_filler_item_name(self) -> str:
        return items.get_random_filler_item_name(self)


    def write_spoiler_header(self, spoiler_handle: TextIO) -> None:
        if self.options.shuffle_maps.value <= self.options.shuffle_maps.option_none:
            return
        for map_entrance, mapped_map in self.er_placement_pairings:
            self.multiworld.spoiler.set_entrance(map_entrance + " entrance", mapped_map, "entrance", self.player)


    def fill_slot_data(self) -> Mapping[str, Any]:
        slot_data: dict[str, object] = {"options": self.options.as_dict(
            "goal_condition", "goal_heartside", "required_heart_percentage", "randomize_required_hearts",
            "lobbies", "exclude_maps", "exclude_difficulties", "shuffle_maps",
            "vanilla_items_starting_percentage", "place_common_items_early", "map_progression", "extra_progression_items", "extra_heart_items",
            "logic_difficulty", "collect_on_heartside_complete",
            "cat_sanity", "gym_sanity", "silver_sanity", "golden_sanity"),
            "heartside_heart_requirements": {
                maps.Maps.HEARTSIDES.index(heartside_name) + 1: heart_number
                for heartside_name, heart_number in self.required_hearts_dict.items()},
            "unrandomized_interactables": items.get_unrandomized_mw_items(set(self.added_items.values())),
            "goal_maps": [i.SID for i in self.goal_maps]}

        allowed_map_sids = {i.SID for i in self.full_map_data.enabled_maps.values()}
        slot_data["allowed_maps"] = list(allowed_map_sids)

        slot_data["enabled_difficulties"] = self.full_map_data.enabled_difficulties

        if self.options.shuffle_maps.value >= self.options.shuffle_maps.option_none:
            slot_data["er_placement_state"] = self.er_placement_pairings
            map_data_er_placements = regions.get_placement_dict_from_er_placement(self.er_placement_pairings, self.full_map_data.enabled_maps)
            slot_data["SID_placement_dict"] = {i.SID: j.SID for i, j in map_data_er_placements.items()}

        return slot_data
