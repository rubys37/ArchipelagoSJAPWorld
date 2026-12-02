from __future__ import annotations
from dataclasses import dataclass
import pkgutil
import pickle

from typing import TYPE_CHECKING

from BaseClasses import ItemClassification, Location

if TYPE_CHECKING:
    from .world import StrawberryJamWorld

@dataclass
class LocationData:
    SID: str
    map_name: str
    name: str
    world_id: int
    berry: bool
    clear: bool
    silver: bool
    cat: int
    gym: bool
    logic: list[str]

    def __hash__(self) -> int:
        return hash(self.SID)

    @classmethod
    def from_dict(cls, data: dict) -> LocationData:
        return LocationData(name=data["Human Readable Name"],
                            SID=data["Location ID"],
                            map_name=data["Map Name"],
                            world_id=data["APWorld Location ID"],
                            berry=data["Berry"],
                            clear=data["Clear"],
                            silver=data["Silver"],
                            cat=data["Cat"],
                            gym=data["Gym"],
                            logic=data["Logic"])

pickled_logic_data = pkgutil.get_data(__name__, "data/SJArchipelago_Tables - LocationLogic.pickle")
logic_table: dict[str, list[str]] = pickle.loads(pickled_logic_data)

pickled_location_data = pkgutil.get_data(__name__, "data/SJArchipelago_Tables - LocationIDs.pickle")
location_table_pickle: dict[str, dict[str, object]] = pickle.loads(pickled_location_data)

for location_primitive in location_table_pickle.values():
    location_primitive["Logic"] = logic_table[location_primitive["Human Readable Name"]]

location_table : dict[str, LocationData] = {i: LocationData.from_dict(j) for i, j in location_table_pickle.items()}


class StrawberryJamLocation(Location):
    game = "Strawberry Jam"


def get_location_names_with_ids(location_names: list[str]) -> dict[str, int | None]:
    return {location_name: location_table[location_name].world_id for location_name in location_names}


def create_regular_locations(world: "StrawberryJamWorld") -> dict[str, LocationData]:
    # first, we iterate through locations and add enabled locations to a dictionary mapping region name to that list

    location_types = ["berry", "clear"]
    if world.options.cat_sanity.value == 1:
        location_types.append("cat1")
    if world.options.cat_sanity.value == 2:
        location_types.append("cat2")
    if world.options.cat_sanity.value == 3:
        location_types.append("cat3")
    if world.options.gym_sanity.value:
        location_types.append("gym")
    if world.options.silver_sanity.value > world.options.silver_sanity.option_none:
        location_types.append("silver")

    locations_added: dict[str, LocationData] = {}
    # i refuse to run into reference problems. even though it wont.
    map_to_location: dict[str, list[LocationData]] = {map_data.name: [].copy() for map_data in world.full_map_data.enabled_maps.values()}
    for location in location_table.values():
        if (location.map_name not in world.full_map_data.enabled_maps and
            location.map_name not in world.full_map_data.enabled_heartsides and
            location.map_name not in world.full_map_data.enabled_lobbies):
            continue
        if location.berry or location.clear:
            map_to_location[location.map_name].append(location)
            locations_added[location.map_name] = location
            continue
        if 0 < location.cat <= 3 and "cat3" in location_types:
            map_to_location[location.map_name].append(location)
            locations_added[location.map_name] = location
            continue
        elif 0 < location.cat <= 2 and "cat2" in location_types:
            map_to_location[location.map_name].append(location)
            locations_added[location.map_name] = location
            continue
        elif 0 < location.cat <= 1 and "cat1" in location_types:
            map_to_location[location.map_name].append(location)
            locations_added[location.map_name] = location
            continue
        if location.gym and "gym" in location_types:
            map_to_location[location.map_name].append(location)
            locations_added[location.map_name] = location
            continue
        if location.silver and "silver" in location_types:
            max_silver_difficulty = world.options.silver_sanity.value
            map_name = location.map_name
            map_data = world.full_map_data.enabled_maps[map_name]
            if not map_data.difficulty <= max_silver_difficulty:
                continue
            map_to_location[location.map_name].append(location)
            locations_added[location.map_name] = location
            continue

    for region_name, locations in map_to_location.items():
        region = world.get_region(region_name)
        location_names = [i.name for i in locations]
        locations_str_to_ids = get_location_names_with_ids(location_names)

        region.add_locations(locations_str_to_ids)

    return locations_added


def create_heartside_goal(world: "StrawberryJamWorld") -> dict[str, list[str]]:
    goal_heartsides = world.goal_maps
    part_heartside_count = 0
    events_added: dict[str, list[str]] = {}

    for heartside_data in goal_heartsides:
        part_goal_region = world.get_region(heartside_data.name)
        location_mirror = None
        for location in world.added_locations.values():
            if location.map_name == heartside_data.name and location.clear:
                location_mirror = location
                break
        if not location_mirror:
            raise ValueError("Can not find location to associate with goal condition.")

        logic = location_mirror.logic
        event_name = f"Clear Heartside {heartside_data.name}"
        part_goal_region.add_event(event_name, "Part-Goal")
        events_added[event_name] = logic
        part_heartside_count += 1

    overworld = world.get_region("Overworld")
    overworld.add_event("Clear All Goal Heartsides", "Victory", lambda state: state.has("Part-Goal", world.player, count=part_heartside_count))

    return events_added
