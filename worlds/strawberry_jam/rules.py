from __future__ import annotations

import math
from typing import TYPE_CHECKING

from rule_builder.options import OptionFilter
from rule_builder.rules import Has, HasAll, Rule

if TYPE_CHECKING:
    from .world import StrawberryJamWorld
    from .maps import MapData



def set_all_rules(world: "StrawberryJamWorld") -> None:
    # In order for AP to generate an item layout that is actually possible for the player to complete,
    # we need to define rules for our Entrances and Locations.
    # Note: Regions do not have rules, the Entrances connecting them do!
    # We'll do entrances first, then locations, and then finally we set our victory condition.

    set_all_entrance_rules(world)
    set_basic_location_rules(world)
    set_completion_condition(world)


def set_required_hearts(world: "StrawberryJamWorld") -> dict[MapData, int]:
    required_hearts_dict: dict[MapData, int] = {}
    for heartside_name, heartside_data in world.full_map_data.enabled_heartsides.items():
        initial_required_hearts = world.full_map_data.DEFAULT_REQUIRED_HEARTS_FOR_HEARTSIDE[heartside_data.name]
        percent_required_hearts = world.options.required_heart_percentage.value / 100
        required_hearts = math.ceil(initial_required_hearts * percent_required_hearts)
        required_hearts_dict[heartside_data] = required_hearts
    return required_hearts_dict


def set_all_entrance_rules(world: "StrawberryJamWorld") -> None:
    for map_data, entrance_data in world.map_entrance_data.items():
        if map_data.main_map or map_data.gym:
            # get required progressive difficulties, which is the index of difficulty in the enabled difficulties
            difficulty = map_data.difficulty
            difficulty_index = world.full_map_data.enabled_difficulties.index(difficulty)
            entrance_in = entrance_data.entrance_in
            has_required_difficulty = Has("Progressive Difficulty", count=difficulty_index)
            world.set_rule(entrance_in, has_required_difficulty)

        if map_data.heartside:
            # get adjusted required hearts
            required_hearts = world.required_hearts_dict[map_data]
            heart_name = world.full_map_data.HEARTSIDE_NAME_TO_HEART_NAME[map_data.name]

            entrance_in = entrance_data.entrance_in
            has_required_hearts = Has(heart_name, count=required_hearts)
            world.set_rule(entrance_in, has_required_hearts)


def set_basic_location_rules(world: "StrawberryJamWorld") -> None:
    for location_data in world.added_locations.values():
        if not location_data.logic:
            world.set_rule(world.get_location(location_data.name), lambda state: True)
            continue
        logic = [item for item in location_data.logic if item in world.added_items]
        world.set_rule(world.get_location(location_data.name), HasAll(*logic))


def set_event_rules(world: "StrawberryJamWorld") -> None:
    events_logic = world.added_events
    for event_name, logic in events_logic.items():
        logic_items = [item for item in logic if item in world.added_items]
        event = world.get_location(event_name)
        world.set_rule(event, HasAll(*logic_items))


def set_completion_condition(world: "StrawberryJamWorld") -> None:
    world.set_completion_rule(Has("Victory"))
