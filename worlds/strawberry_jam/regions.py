from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from typing import TYPE_CHECKING
from BaseClasses import Region, Entrance, EntranceType
from entrance_rando import disconnect_entrance_for_randomization, randomize_entrances, bake_target_group_lookup

if TYPE_CHECKING:
    from .maps import MapData
    from .world import StrawberryJamWorld
    from entrance_rando import ERPlacementState


class EntranceGroup(Enum):
    TO_MAP = 1
    TO_LOBBY = 2


@dataclass
class MapEntranceData:
    randomize: bool
    entrance_in: Entrance
    entrance_out: Entrance
    map_data: MapData | None = None  # this is used only in the case of entrances and exits into main maps.

    @classmethod
    def connect_map_data(cls, world: "StrawberryJamWorld", map_data: MapData) -> MapEntranceData:
        lobby = map_data.connecting_lobby
        lobby_region = world.get_region(lobby)
        map_region = world.get_region(map_data.name)

        entrance_name = f"{map_region.name} Entrance"
        exit_name = f"{map_region.name} Exit"
        to_map = lobby_region.connect(map_region, entrance_name)
        from_map = map_region.connect(lobby_region, exit_name)

        # we need to turn these to two-way entrances to enable entrance randomization correctly
        to_map.randomization_type = EntranceType.TWO_WAY
        from_map.randomization_type = EntranceType.TWO_WAY

        # these group specify what entrances can be replaced by other entrances.
        to_map.randomization_group = EntranceGroup.TO_MAP.value
        from_map.randomization_group = EntranceGroup.TO_LOBBY.value

        # check randomization type to see if we need to randomize these entrances.
        map_rando = world.options.map_rando
        map_rando_type = map_rando.value

        # this is just to handle the multivalue options essentially.
        map_rando_dict = {map_rando.option_none: None,
                          map_rando.option_main_maps: [map_rando.option_main_maps],
                          map_rando.option_gyms: [map_rando.option_main_maps, map_rando.option_gyms],
                          map_rando.option_heartsides: [map_rando.option_main_maps, map_rando.option_heartsides],
                          map_rando.option_gyms_heartsides: [map_rando.option_main_maps, map_rando.option_gyms, map_rando.option_heartsides]}
        map_rando_types = map_rando_dict[map_rando_type]

        if not map_rando_types:
            randomize = False
        elif map_data.main_map and map_rando.option_main_maps in map_rando_types:
            randomize = True
        elif map_data.gym and map_rando.option_gyms in map_rando_types:
            randomize = True
        elif map_data.heartside and map_rando.option_heartsides in map_rando_types:
            randomize = True
        else:
            randomize = False

        return cls(randomize=randomize, entrance_in=to_map, entrance_out=from_map, map_data=map_data)


def create_all_regions(world: "StrawberryJamWorld") -> dict[str, Region]:
    overworld = Region("Overworld", world.player, world.multiworld)
    maps = world.full_map_data

    regions = [overworld]

    enabled_lobbies = maps.enabled_lobbies.values()
    enabled_maps = maps.enabled_maps.values()

    for lobby in enabled_lobbies:
        regions.append(Region(lobby.name, world.player, world.multiworld))
    for map_data in enabled_maps:
        regions.append(get_region_from_map_object(world, map_data))

    world.multiworld.regions += regions
    return {i.name: i for i in regions}


def get_region_from_map_object(world: "StrawberryJamWorld", map_data: MapData) -> Region:
    name = map_data.name
    return Region(name, world.player, world.multiworld)


def connect_initial_regions(world: "StrawberryJamWorld") -> None:
    regions_dict = world.get_region
    prologue = regions_dict("Prologue")
    overworld = regions_dict("Overworld")
    prologue_exit = prologue.connect(overworld, "Prologue Exit")
    prologue_entrance = overworld.connect(prologue, "Prologue Entrance")
    prologue_exit.randomization_group = 0  # this is set by default, but its okay, i want to be verbose
    prologue_entrance.randomization_group = 0  # this is important because group 0 entrances are not randomized.

    # connect lobby regions
    enabled_lobbies = [region for region in world.get_regions() if "Lobby" in region.name]
    for lobby in enabled_lobbies:
        lobby_enter = overworld.connect(lobby, f"{lobby.name} Entrance")
        lobby_exit = lobby.connect(overworld, f"{lobby.name} Exit")
        lobby_enter.randomization_group = 0
        lobby_exit.randomization_group = 0
        lobby_enter.randomization_type = EntranceType.TWO_WAY
        lobby_exit.randomization_type = EntranceType.TWO_WAY


def connect_maps_vanilla(world: "StrawberryJamWorld") -> dict[MapData, MapEntranceData]:
    created_entrances = dict()
    for map_name, map_data in world.full_map_data.enabled_maps.items():
        if map_data.lobby:
            continue
        if map_name == "Prologue":
            continue
        created_entrances[map_data] = MapEntranceData.connect_map_data(world, map_data)
    return created_entrances


def er_handler(world: "StrawberryJamWorld", entrances_data: list[MapEntranceData]) -> ERPlacementState:
    disconnect_entrances_for_randomization(entrances_data)
    # taken from the docs page about entrance randomization
    def randomize_within_same_group(group: int) -> list[int]:
        return [2] if group == 1 else [1]
        return [group]
    identity_group_lookup = bake_target_group_lookup(world, randomize_within_same_group)
    return randomize_entrances(world, True, identity_group_lookup)


def disconnect_entrances_for_randomization(entrances_data: list[MapEntranceData]):
    for entrance_datum in entrances_data:
        if entrance_datum.randomize:
            disconnect_entrance_for_randomization(entrance_datum.entrance_in, 1)
            disconnect_entrance_for_randomization(entrance_datum.entrance_out, 2)


def get_placement_dict_from_er_placement(er_placements: ERPlacementState, map_data: dict[str, MapData]):
    placement_dict: dict[str, str] = {}
    for entrance in er_placements.placements:
        if entrance.name.endswith("Exit"):
            continue
        # trim off the entrance.
        entrance_map_name = entrance.name[:-9]
        connected_map_name = entrance.connected_region.name if entrance.connected_region else ""
        entrance_map_sid = map_data[entrance_map_name].SID
        connected_map_sid = map_data[connected_map_name].SID
        placement_dict[entrance_map_sid] = connected_map_sid
    return placement_dict
