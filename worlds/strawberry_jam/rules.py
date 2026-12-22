from __future__ import annotations

import math
from typing import TYPE_CHECKING

from rule_builder.options import OptionFilter
from rule_builder.rules import Has, HasAll, Rule, CanReachLocation
from .maps import Maps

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
    set_event_rules(world)
    set_completion_condition(world)


def set_required_hearts(world: "StrawberryJamWorld") -> dict[str, int]:
    enabled_heartsides = world.full_map_data.enabled_heartsides.keys()
    required_hearts_dict: dict[str, int] = {heartside_name: 0 for heartside_name in Maps.HEARTSIDES
                                            if heartside_name in enabled_heartsides}
    for map_data in world.full_map_data.enabled_maps.values():
        if ((not map_data.main_map) or
            Maps.convert(map_data.connecting_lobby, Maps.LOBBIES, Maps.HEARTSIDES) not in enabled_heartsides):
            continue
        heartside_name = Maps.convert(map_data.connecting_lobby, Maps.LOBBIES, Maps.HEARTSIDES)
        required_hearts_dict[heartside_name] += 1

    # adjust for percentage required hearts
    percent_required_hearts = world.options.required_heart_percentage.value / 100
    for heartside_name, required_hearts in required_hearts_dict.items():
        required_hearts = math.ceil(required_hearts * percent_required_hearts)
        required_hearts_dict[heartside_name] = required_hearts

    return required_hearts_dict


def set_all_entrance_rules(world: "StrawberryJamWorld") -> None:
    for map_data, entrance_data in world.map_entrance_data.items():
        if map_data.main_map or map_data.gym:
            if world.options.map_progression.value == world.options.map_progression.option_unlock_all:
                # progressive unlocks should only be used if maps are locked at all.
                continue
            if world.options.map_progression.value == world.options.map_progression.option_progressive_difficulty:
                # get required progressive difficulties, which is the index of difficulty in the enabled difficulties
                difficulty = map_data.difficulty
                difficulty_index = world.full_map_data.enabled_difficulties.index(difficulty)
                if difficulty_index != 0:
                    entrance_in = entrance_data.entrance_in
                    has_required_difficulty = Has("Progressive Difficulty", count=difficulty_index)
                    world.set_rule(entrance_in, has_required_difficulty)
                continue
            if world.options.map_progression.value == world.options.map_progression.option_progressive_lobby:
                connecting_lobby = map_data.connecting_lobby
                lobby_index = list(world.full_map_data.enabled_lobbies).index(connecting_lobby)
                if lobby_index != 0:
                    entrance_in = entrance_data.entrance_in
                    has_required_lobby = Has("Progressive Lobby", count=lobby_index)
                    world.set_rule(entrance_in, has_required_lobby)

        if map_data.heartside:
            # get adjusted required hearts
            required_hearts = world.required_hearts_dict[map_data.name]
            lobby_name = map_data.connecting_lobby
            heart_name = Maps.convert(lobby_name, Maps.LOBBIES, Maps.HEARTS)

            entrance_in = entrance_data.entrance_in
            has_required_hearts = Has(heart_name, count=required_hearts)
            world.set_rule(entrance_in, has_required_hearts)


def set_basic_location_rules(world: "StrawberryJamWorld") -> None:
    for location_data in world.added_locations.values():
        if len(location_data.logic) == 0:
            world.set_rule(world.get_location(location_data.name), lambda state: True)
            continue

        world.set_rule(world.get_location(location_data.name), HasAll(*location_data.logic))


def set_event_rules(world: "StrawberryJamWorld") -> None:
    events_logic = world.added_events
    for event_name, logic in events_logic.items():
        event = world.get_location(event_name)
        world.set_rule(event, HasAll(*logic))


def set_completion_condition(world: "StrawberryJamWorld") -> None:
    world.set_completion_rule(Has("Victory"))
