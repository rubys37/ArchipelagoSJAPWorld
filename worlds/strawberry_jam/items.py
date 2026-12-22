from __future__ import annotations

import math
from typing import TYPE_CHECKING
from BaseClasses import Item, ItemClassification
from Options import OptionError
from .data.itemdata import item_table, SJItemData


from .maps import Maps

if TYPE_CHECKING:
    from .world import StrawberryJamWorld
    from .locations import SJLocationData


class StrawberryJamItem(Item):
    game = "Celeste: Strawberry Jam"


filler_items: list[SJItemData] = [i for i in item_table.values() if i.classification == ItemClassification.filler]
vanilla_items: dict[str, SJItemData] = {i.name: i for i in item_table.values() if i.vanilla}


def get_item_groups() -> dict[str, set[str]]:
    item_groups: dict[str, set[str]] = {}
    for item in item_table.values():
        group = item.group
        if not group:
            continue
        item_groups.setdefault(group, set()).add(item.name)
    return item_groups


def get_random_filler_item_name(world: "StrawberryJamWorld") -> str:
    return world.random.choice(filler_items).name


def create_item_with_correct_classification(world: "StrawberryJamWorld", name: str) -> StrawberryJamItem:
    item_data = item_table[name]
    return StrawberryJamItem(name, item_data.classification, item_data.world_id, world.player)


def create_all_items(world: "StrawberryJamWorld") -> dict[str, SJItemData]:
    itempool: list[StrawberryJamItem | Item] = []
    added_items: list[SJItemData] = []

    logic_items: set[str] = set()
    for location in world.added_locations.values():
        if location.logic:
            logic_items.update(set(location.logic))


    # add entity items required for logic
    for item_name in logic_items:
        item_data = item_table[item_name]
        added_items.append(item_data)


    # add required hearts. these are only created for the item pool if options.randomize_required_hearts is true.
    # otherwise, they will be created later.
    if world.options.randomize_required_hearts.value:

        for heartside_name, required_hearts in world.required_hearts_dict.items():
            heart_name = Maps.convert(heartside_name, Maps.HEARTSIDES, Maps.HEARTS)
            heart_item_data = item_table[heart_name]

            available_hearts = required_hearts + world.options.extra_heart_items.value
            for _ in range(available_hearts):
                added_items.append(heart_item_data)


    # add in required progressive items
    if world.options.map_progression.value == world.options.map_progression.option_progressive_difficulty:
        required_difficulties = len(world.full_map_data.enabled_difficulties)
        if required_difficulties != 1:
            available_progressive_difficulties = required_difficulties + world.options.extra_progression_items.value
            progressive_difficulty_data = item_table["Progressive Difficulty"]
            for _ in range(available_progressive_difficulties):
                added_items.append(progressive_difficulty_data)


    if world.options.map_progression.value == world.options.map_progression.option_progressive_lobby:
        required_lobbies = len(world.full_map_data.enabled_lobbies)
        if required_lobbies != 1:
            # when required lobbies is 1, we dont need any progressive stuff to unlock the maps of the lobby.
            available_progressive_lobbies = required_lobbies + world.options.extra_progression_items.value
            progressive_lobby_data = item_table["Progressive Lobby"]
            for _ in range(available_progressive_lobbies):
                added_items.append(progressive_lobby_data)


    # add items from added_items to itempool:
    for item in added_items:
        mw_item = world.create_item(item.name)
        itempool.append(mw_item)


    # i think a determinism error here is caused by items being in a random order in this list. fix the order.
    itempool.sort(key=lambda item: item.code)
    # we want to push a certain amount of vanilla items, rounding up.
    precollection_items = [i for i in itempool if item_table[i.name].vanilla]

    percent_vanilla = world.options.vanilla_items_starting_percentage.value / 100
    vanilla_items_to_push = math.ceil(percent_vanilla * len(precollection_items))
    for _ in range(vanilla_items_to_push):
        item = world.random.choice(precollection_items)
        precollection_items.remove(item)
        itempool.remove(item)
        world.push_precollected(item)


    # creating filler and adding to itempool
    number_of_items = len(itempool)
    number_of_unfilled_locations = len(world.multiworld.get_unfilled_locations(world.player))
    needed_number_of_filler_items = number_of_unfilled_locations - number_of_items
    if not world.options.randomize_required_hearts:
        needed_number_of_filler_items -= len(get_locations_for_heart_placement(world))

    if needed_number_of_filler_items < 0:
        raise OptionError(f"Too many items are needed for logic without enough locations to place at.\n"
                          f"Number of items required for logic: {len(itempool)}.\n"
                          f"Number of locations available to fill: {needed_number_of_filler_items + len(itempool)}")
    itempool += [world.create_filler() for _ in range(needed_number_of_filler_items)]


    # add itempool to multiworld
    world.multiworld.itempool += itempool

    return {i.name: i for i in added_items}


def set_early_items(world: StrawberryJamWorld) -> None:
    early_items = ["Dash Crystals", "Double Dash Crystals", "Coins", "Springs"]
    for item in early_items:
        if item_table[item] in world.added_items.keys():
            world.multiworld.early_items[world.player][item] = 1


def get_locations_for_heart_placement(world: StrawberryJamWorld) -> list[SJLocationData]:
    ignored_map_clears = [
        "Prologue",
    ]
    ignored_map_clears.extend(Maps.HEARTSIDES)
    clears = list()

    # if 2 gyms are randomized into the same lobby, there absolutely needs to be a heart at one of those gyms.
    # so we just add a heart at a random gym location to avoid this.
    if world.options.shuffle_maps.value >= world.options.shuffle_maps.option_gyms:
        gyms = [i for i in world.added_locations.values() if i.gym]
        gym_maps_to_locations: dict[str, list[SJLocationData]] = {i.name: list() for i in world.full_map_data.enabled_maps.values() if i.gym}
        for gym_location in gyms:
            gym_maps_to_locations[gym_location.map_name].append(gym_location)
        clears.extend([world.random.choice(gym_location_list) for gym_location_list in gym_maps_to_locations.values()])

    clears.extend([i for i in world.added_locations.values() if i.clear and i.map_name not in ignored_map_clears])
    return clears


def add_hearts_to_map_clears(world: StrawberryJamWorld) -> None:
    clears = get_locations_for_heart_placement(world)
    for location in clears:
        region_name = location.map_name
        region = world.get_region(region_name)
        entrance = region.entrances[0]
        connected_lobby_region = entrance.parent_region
        heart_name = Maps.convert(connected_lobby_region.name, Maps.LOBBIES, Maps.HEARTS)
        mw_location = world.get_location(location.name)
        mw_location.place_locked_item(world.create_item(heart_name))


def get_unrandomized_mw_items(added_mw_items: set[SJItemData]) -> set[int]:
    interactables = {item_data.world_id for item_data in item_table.values() if item_data.world_id < 1000}
    added_interactables = {item.world_id for item in added_mw_items if item.world_id and item.world_id < 1000}
    unrandomized_interactables = interactables - added_interactables
    return unrandomized_interactables
