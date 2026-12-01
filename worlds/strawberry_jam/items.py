from __future__ import annotations

import math
from typing import TYPE_CHECKING
from BaseClasses import Item, ItemClassification
import pickle
from dataclasses import dataclass
import pkgutil

if TYPE_CHECKING:
    from .world import StrawberryJamWorld


class StrawberryJamItem(Item):
    game = "Strawberry Jam"


@dataclass(frozen=True)
class ItemData:
    name: str
    world_id: int
    classification: ItemClassification
    vanilla: bool

    @classmethod
    def from_dict(cls, data: dict) -> ItemData:
        classification_str = data["classification"]
        match classification_str:
            case "Progression":
                classification = ItemClassification.progression
            case "Useful":
                classification = ItemClassification.useful
            case "Filler":
                classification = ItemClassification.filler
            case "Trap":
                classification = ItemClassification.trap
            case _:
                classification = ItemClassification.filler

        return ItemData(name=data["Item Name"],
                        world_id=data["APWorld ID"],
                        classification=classification,
                        vanilla=data["Vanilla"])

pickled_item_data = pkgutil.get_data(__name__, "data/SJArchipelago_Tables - ItemIDs.pickle")
item_table = pickle.loads(pickled_item_data)
item_table : dict[str, ItemData] = {i: ItemData.from_dict(j) for i, j in item_table.items()}
filler_items: list[ItemData] = [i for i in item_table.values() if i.classification == ItemClassification.filler]


def get_random_filler_item_name(world: "StrawberryJamWorld") -> str:
    return world.random.choice(filler_items).name


def create_item_with_correct_classification(world: "StrawberryJamWorld", name: str) -> StrawberryJamItem:
    item_data = item_table[name]
    return StrawberryJamItem(name, item_data.classification, item_data.world_id, world.player)


def create_all_items(world: "StrawberryJamWorld") -> dict[str, ItemData]:
    itempool: list[StrawberryJamItem | Item] = []

    logic_items = set()
    for location in world.added_locations.values():
        if location.logic:
            logic_items.update(set(location.logic))

    vanilla_items: list[str] = []
    added_items: list[ItemData] = []
    # add progression items required for logic
    for item_name in logic_items:
        item_data = item_table[item_name]
        added_items.append(item_data)
        itempool.append(world.create_item(item_data.name))
        if item_data.vanilla:
            vanilla_items.append(item_data.name)

    # add required hearts
    for heartside_data, required_hearts in world.required_hearts_dict.items():
        heart_name = world.full_map_data.HEARTSIDE_NAME_TO_HEART_NAME[heartside_data.name]
        heart_item_data = item_table[heart_name]
        available_hearts = math.ceil(required_hearts * 1.1)
        for _ in range(available_hearts):
            added_items.append(heart_item_data)
            itempool.append(world.create_item(heart_name))

    required_difficulties = len(world.full_map_data.enabled_difficulties)
    available_progressive_difficulties = math.ceil(required_difficulties * 1.1)
    progressive_difficulty_data = item_table["Progressive Difficulty"]
    for _ in range(available_progressive_difficulties):
        added_items.append(progressive_difficulty_data)
        itempool.append(world.create_item("Progressive Difficulty"))

    # creating filler
    number_of_items = len(itempool)
    number_of_unfilled_locations = len(world.multiworld.get_unfilled_locations(world.player))
    needed_number_of_filler_items = number_of_unfilled_locations - number_of_items
    itempool += [world.create_filler() for _ in range(needed_number_of_filler_items)]

    world.multiworld.itempool += itempool

    # we want to push a certain amount of vanilla items, rounding up.
    # get StrawberryJamItem instead of ItemData
    precollection_items = [i for i in itempool if i.name in vanilla_items]
    percent_vanilla = world.options.vanilla_items_starting_percentage.value / 100
    vanilla_items_to_push = math.ceil(percent_vanilla * len(precollection_items))
    for i in range(vanilla_items_to_push):
        item = world.random.choice(precollection_items)
        precollection_items.remove(item)
        world.push_precollected(item)

    return {i.name: i for i in added_items}


def get_added_vanilla(item_data: list[ItemData]):
    return [i for i in item_data if i.vanilla]