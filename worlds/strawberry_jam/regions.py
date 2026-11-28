from __future__ import annotations

from typing import TYPE_CHECKING
from BaseClasses import Region, Entrance
from entrance_rando import disconnect_entrance_for_randomization, randomize_entrances, bake_target_group_lookup
from ..AutoWorld import World

if TYPE_CHECKING:
    from .maps import Maps, MapData
    from .world import StrawberryJamWorld


def create_and_connect_regions(world: StrawberryJamWorld, maps: Maps) -> None:
    regions : dict[str, Region] = create_all_regions(world, maps)
    connect_initial_regions(world, regions)


def create_all_regions(world: StrawberryJamWorld, maps: Maps) -> dict[str, Region]:
    overworld = Region("Overworld", world.player, world.multiworld)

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


def connect_initial_regions(world: StrawberryJamWorld, regions: dict[str, Region]) -> None:
    prologue = regions["Prologue"]
    overworld = regions["Overworld"]
    prologue.connect(overworld, "RTM from Prologue")
    overworld.connect(prologue, "Enter Prologue")
    enabled_lobbies = [region for name, region in regions.items() if "Lobby" in name]
    for lobby in enabled_lobbies:
        overworld.connect(lobby, f"Enter {lobby.name}")
        lobby.connect(overworld, f"RTM from {lobby.name}")


def connect_maps_vanilla(world: StrawberryJamWorld, regions: dict[str, Region], maps: Maps) -> list[Entrance]:
    created_entrances = []
    for map_data in maps.enabled_maps.values():
        if map_data.lobby:
            continue
        if map_data.name == "Prologue":
            continue
        lobby = map_data.connecting_lobby
        created_entrances += connect_lobby_to_map(world.get_region(lobby), world.get_region(map_data.name))
    return created_entrances


def connect_lobby_to_map(lobby_region: Region, map_region: Region) -> tuple[Entrance, Entrance]:
    entrance_name = f"{map_region.name} Entrance"
    exit_name = f"{map_region.name} Exit"
    to_map = lobby_region.connect(map_region, entrance_name)
    from_map = map_region.connect(lobby_region, exit_name)

    # we need to turn these to two-way entrances to enable entrance randomization correctly
    to_map.randomization_type = Entrance.randomization_type.TWO_WAY
    from_map.randomization_type = Entrance.randomization_type.TWO_WAY

    return to_map, from_map

