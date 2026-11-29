from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from typing import TYPE_CHECKING
from BaseClasses import Region, Entrance
from entrance_rando import disconnect_entrance_for_randomization, randomize_entrances, bake_target_group_lookup

if TYPE_CHECKING:
    from .maps import Maps, MapData
    from .world import StrawberryJamWorld


class EntranceGroup(Enum):
    TO_MAP = 1
    TO_LOBBY = 2


@dataclass
class EntranceData:
    randomize: bool
    entrance_in: Entrance
    entrance_out: Entrance
    map_data: MapData | None = None  # this is used only in the case of entrances and exits into main maps.

    @classmethod
    def connect_regions(cls, lobby_region: Region, map_region: Region):
        entrance_name = f"{map_region.name} Entrance"
        exit_name = f"{map_region.name} Exit"
        to_map = lobby_region.connect(map_region, entrance_name)
        from_map = map_region.connect(lobby_region, exit_name)

        # we need to turn these to two-way entrances to enable entrance randomization correctly
        to_map.randomization_type = Entrance.randomization_type.TWO_WAY
        from_map.randomization_type = Entrance.randomization_type.TWO_WAY

        # these group specify what entrances can be replaced by other entrances.
        to_map.randomization_group = EntranceGroup.TO_MAP.value
        from_map.randomization_group = EntranceGroup.TO_LOBBY.value

        cls()


def create_all_regions(world: StrawberryJamWorld) -> dict[str, Region]:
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


def get_region_from_map_object(world: StrawberryJamWorld, map_data: MapData) -> Region:
    name = map_data.name
    return Region(name, world.player, world.multiworld)


def connect_initial_regions(world: StrawberryJamWorld) -> None:
    regions_dict = world.get_region
    prologue = regions_dict("Prologue")
    overworld = regions_dict("Overworld")
    prologue_exit = prologue.connect(overworld, "Prologue Exit")
    prologue_entrance = overworld.connect(prologue, "Prologue Entrance")
    prologue_exit.randomization_group = 0  # this is set by default, but its okay, i want to be verbose
    prologue_entrance.randomization_group = 0  # this is important because group 0 entrances are not randomized.

    enabled_lobbies = [region for region in world.get_regions() if "Lobby" in region.name]
    for lobby in enabled_lobbies:
        lobby_enter = overworld.connect(lobby, f"{lobby.name} Entrance")
        lobby_exit = lobby.connect(overworld, f"{lobby.name} Exit")
        lobby_enter.randomization_group = 0
        lobby_exit.randomization_group = 0
        lobby_enter.randomization_type = Entrance.randomization_type.TWO_WAY
        lobby_exit.randomization_type = Entrance.randomization_type.TWO_WAY


def connect_maps_vanilla(world: StrawberryJamWorld) -> dict[str, tuple[Entrance, Entrance]]:
    created_entrances = dict()
    for map_name, map_data in world.full_map_data.enabled_maps.items():
        if map_data.lobby:
            continue
        if map_name == "Prologue":
            continue
        lobby = map_data.connecting_lobby
        created_entrances[map_name] = connect_lobby_to_map(world.get_region(lobby), world.get_region(lobby))
    return created_entrances


def connect_lobby_to_map(lobby_region: Region, map_region: Region) -> tuple[Entrance, Entrance]:
    entrance_name = f"{map_region.name} Entrance"
    exit_name = f"{map_region.name} Exit"
    to_map = lobby_region.connect(map_region, entrance_name)
    from_map = map_region.connect(lobby_region, exit_name)

    # we need to turn these to two-way entrances to enable entrance randomization correctly
    to_map.randomization_type = Entrance.randomization_type.TWO_WAY
    from_map.randomization_type = Entrance.randomization_type.TWO_WAY

    # these group specify what entrances can be replaced by other entrances.
    to_map.randomization_group = EntranceGroup.TO_MAP.value
    from_map.randomization_group = EntranceGroup.TO_LOBBY.value

    return to_map, from_map


def filter_entrances_to_disconnect(world: StrawberryJamWorld, entrances: dict[str, tuple[Entrance, Entrance]]):
    map_data = world.full_map_data.map_data
    option = world.options.map_rando
    map_rando_choice = option.value
    entrances_to_randomize = list()

    randomize_heartsides = False
    randomize_gyms = False
    match map_rando_choice:
        case option.option_none:
            return None
        case option.option_main_maps:
            pass  # already handled. its assumed that maps will be randomized if this is called. else, it will return.
        case option.option_gyms:
            randomize_gyms = True
        case option.option_heartsides:
            randomize_heartsides = True
        case option.option_gyms_heartsides:
            randomize_heartsides = True
            randomize_gyms = True

    for map_name, entrance in entrances:
        data = map_data[map_name]
        if data.heartside and randomize_heartsides:
            entrances_to_randomize.extend(entrance)
            continue
        if data.gym and randomize_gyms:
            entrances_to_randomize.extend(entrances)
            continue
        entrances_to_randomize.extend(entrances)

    return entrances_to_randomize


def disconnect_entrances_for_randomization(entrances: list[Entrance]):
    for entrance in entrances:
        disconnect_entrance_for_randomization(entrance)

