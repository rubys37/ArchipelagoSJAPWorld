from __future__ import annotations

import math
from typing import TYPE_CHECKING, Optional
from BaseClasses import Item, ItemClassification
import pickle
from dataclasses import dataclass, field
import pkgutil

from .maps import Maps

if TYPE_CHECKING:
    from .world import StrawberryJamWorld
    from .locations import SJLocationData


class StrawberryJamItem(Item):
    game = "Strawberry Jam"


@dataclass(frozen=True)
class SJItemData:
    name: str
    world_id: int
    classification: ItemClassification
    vanilla: bool
    mw_items: list[StrawberryJamItem] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> SJItemData:
        classification_str = data["classification"]
        classification_dict = {
            "Progression": ItemClassification.progression,
            "Useful": ItemClassification.useful,
            "Filler": ItemClassification.filler,
            "Trap": ItemClassification.trap
        }
        classification = classification_dict.get(classification_str, ItemClassification.filler)

        return SJItemData(name=data["Item Name"],
                          world_id=data["APWorld ID"],
                          classification=classification,
                          vanilla=data["Vanilla"])

pickled_item_data = pkgutil.get_data(__name__, "data/SJArchipelago_Tables - ItemIDs.pickle")
item_table_pickle = pickle.loads(pickled_item_data)
item_table : dict[str, SJItemData] = {i: SJItemData.from_dict(j) for i, j in item_table_pickle.items()}
filler_items: list[SJItemData] = [i for i in item_table.values() if i.classification == ItemClassification.filler]
vanilla_items: dict[str, SJItemData] = {i.name: i for i in item_table.values() if i.vanilla}



def get_random_filler_item_name(world: "StrawberryJamWorld") -> str:
    return world.random.choice(filler_items).name


def create_item_with_correct_classification(world: "StrawberryJamWorld", name: str) -> StrawberryJamItem:
    item_data = item_table[name]
    return StrawberryJamItem(name, item_data.classification, item_data.world_id, world.player)


def create_all_items(world: "StrawberryJamWorld") -> None:
    itempool: list[StrawberryJamItem | Item] = []
    added_items: list[SJItemData] = []

    logic_items = set()
    for location in world.added_locations.values():
        if location.logic:
            logic_items.update(set(location.logic))


    # add progression items required for logic
    for item_name in logic_items:
        item_data = item_table[item_name]
        added_items.append(item_data)


    # add required hearts. these are only created for the item pool if options.randomize_required_hearts is true.
    # otherwise, they will be created later.
    if world.options.randomize_required_hearts.value:

        for heartside_name, required_hearts in world.required_hearts_dict.items():
            heart_name = Maps.convert(heartside_name, Maps.HEARTSIDES, Maps.HEARTS)
            heart_item_data = item_table[heart_name]

            # we need a multiplier. maybe this becomes an option at some point
            multiplier = 1.1

            available_hearts = math.ceil(required_hearts * multiplier)
            for _ in range(available_hearts):
                added_items.append(heart_item_data)


    # add in required progressive difficulties
    required_difficulties = len(world.full_map_data.enabled_difficulties)
    available_progressive_difficulties = math.ceil(required_difficulties * 1.1) # TODO: potentially change this multiplier
    progressive_difficulty_data = item_table["Progressive Difficulty"]
    for _ in range(available_progressive_difficulties):
        added_items.append(progressive_difficulty_data)


    # add items from added_items to itempool:
    for item in added_items:
        mw_item = world.create_item(item.name)
        itempool.append(mw_item)


    # we want to push a certain amount of vanilla items, rounding up.
    # get StrawberryJamItem instead of ItemData
    precollection_items = [i for i in itempool if i.name in vanilla_items]
    percent_vanilla = world.options.vanilla_items_starting_percentage.value / 100
    vanilla_items_to_push = math.ceil(percent_vanilla * len(precollection_items))
    for i in range(vanilla_items_to_push):
        item = world.random.choice(precollection_items)
        precollection_items.remove(item)
        world.push_precollected(item)
        itempool.remove(item)


    # creating filler and adding to itempool
    number_of_items = len(itempool)
    number_of_unfilled_locations = len(world.multiworld.get_unfilled_locations(world.player))
    # TODO - fix bug. on not randomize_required_hearts, generates too much filler.
    needed_number_of_filler_items = number_of_unfilled_locations - number_of_items
    itempool += [world.create_filler() for _ in range(needed_number_of_filler_items)]


    # add itempool to multiworld
    world.multiworld.itempool += itempool


    world.added_mw_items = {i for i in itempool if type(i) is StrawberryJamItem}
    world.added_items = {i.name: i for i in added_items}


def add_hearts_to_map_clears(world: StrawberryJamWorld) -> None:
    ignored_map_clears = [
        "Prologue",
    ]
    ignored_map_clears.extend(Maps.HEARTSIDES)
    clears = []
    if world.options.map_rando.value >= world.options.map_rando.option_gyms:
        gyms = [i for i in world.added_locations.values() if i.gym]
        gym_maps_to_locations: dict[str, list[SJLocationData]] = {i.name: list() for i in world.full_map_data.enabled_maps.values() if i.gym}
        for gym_location in gyms:
            gym_maps_to_locations[gym_location.map_name].append(gym_location)
        clears.extend([world.random.choice(location_list) for location_list in gym_maps_to_locations.values()])

    clears.extend([i for i in world.added_locations.values() if i.clear])
    for location in clears:
        region_name = location.map_name
        if region_name in ignored_map_clears:
            continue
        region = world.get_region(region_name)
        entrance = region.entrances[0]
        connected_lobby_region = entrance.parent_region
        heart_name = Maps.convert(connected_lobby_region.name, Maps.LOBBIES, Maps.HEARTS)
        mw_location = world.get_location(location.name)
        mw_location.place_locked_item(world.create_item(heart_name))


def get_unrandomized_mw_items(added_mw_items: set[StrawberryJamItem]) -> set[int]:
    interactables = {item_data.world_id for item_data in item_table.values() if item_data.world_id < 1000}
    added_interactables = {item.code for item in added_mw_items if item.code and item.code < 1000}
    unrandomized_interactables = interactables - added_interactables
    return unrandomized_interactables
