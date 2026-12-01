from __future__ import annotations
from dataclasses import dataclass
import pkgutil
import pickle

from typing import TYPE_CHECKING

from BaseClasses import ItemClassification, Location
from .options import OptionsHelper
from . import items

if TYPE_CHECKING:
    from BaseClasses import CollectionState
    from Options import OptionError
    from .world import StrawberryJamWorld
    from .maps import MapData
    from .items import ItemData

@dataclass
class LocationData:
    SID: str
    map_name: str
    name: str
    world_id: int
    berry: bool
    clear: bool
    silver: bool
    cat: bool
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
location_table: dict[str, dict[str, object]] = pickle.loads(pickled_location_data)

for no_logic_location in location_table.values():
    no_logic_location["Logic"] = logic_table[no_logic_location["Human Readable Name"]]

location_table : dict[str, LocationData] = {i: LocationData.from_dict(j) for i, j in location_table.items()}


class StrawberryJamLocation(Location):
    game = "Strawberry Jam"


def get_location_names_with_ids(location_names: list[str]) -> dict[str, int | None]:
    return {location_name: location_table[location_name].world_id for location_name in location_names}


def create_regular_locations(world: "StrawberryJamWorld") -> dict[str, LocationData]:
    # first, we iterate through locations and add enabled locations to a dictionary mapping region name to that list

    location_types = ["berry", "clear"]
    if world.options.cat_sanity.value:
        location_types.append("cat")
    if world.options.gym_sanity.value:
        location_types.append("gym")
    if world.options.silver_sanity.value > world.options.silver_sanity.option_none:
        location_types.append("silver")

    locations_added: dict[str, LocationData] = {}
    # i refuse to run into reference problems. even though it wont.
    map_to_location: dict[str, list[LocationData]] = {map_data.name: [].copy() for map_data in world.full_map_data.enabled_maps.values()}
    for location in location_table.values():
        if location.map_name not in world.full_map_data.enabled_maps:
            continue
        if location.berry or location.clear:
            map_to_location[location.map_name].append(location)
            locations_added[location.map_name] = location
            continue
        if location.cat and "cat" in location_types:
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


def create_events(world: "StrawberryJamWorld") -> dict[str, list[str]]:
    goal_condition = world.options.goal_condition
    if goal_condition.value == goal_condition.option_heartside:
        return create_single_heartside_goal(world)
    elif goal_condition.value == goal_condition.option_all_heartsides:
        return create_all_heartside_goal(world)
    raise OptionError("Could not create event, the goal condition entered is invalid.")


def create_single_heartside_goal(world: "StrawberryJamWorld") -> dict[str, list[str]]:
    goal_heartside = OptionsHelper.option_to_heartside[world.options.goal_heartside.value]
    goal_region = world.get_region(goal_heartside)
    location_mirror = None
    for location in world.added_locations.values():
        if location.clear and location.map_name == goal_heartside:
            location_mirror = location
            break
    if not location_mirror:
        raise ValueError("Can not find location to associate with goal condition.")
    logic = location_mirror.logic
    event_name = "Clear Goal Heartside"
    goal_region.add_event(event_name, "Victory")

    return {event_name: logic}


def create_all_heartside_goal(world: "StrawberryJamWorld") -> dict[str, list[str]]:
    heartsides_dict = world.full_map_data.enabled_heartsides
    part_heartside_count = 0
    events_added: dict[str, list[str]] = {}
    for heartside_name, heartside_data in heartsides_dict.items():
        part_goal_region = world.get_region(heartside_name)
        location_mirror = None
        for location in world.added_locations.values():
            if location.map_name == heartside_name and location.clear:
                location_mirror = location
                break
        if not location_mirror:
            raise ValueError("Can not find location to associate with goal condition.")
        logic = location_mirror.logic
        event_name = f"Clear Heartside {heartside_name}"
        part_goal_region.add_event(event_name, "Part-Goal")
        events_added[event_name] = logic
        part_heartside_count += 1

    overworld = world.get_region("Overworld")
    overworld.add_event("Clear All Goal Heartsides", "Victory", lambda state: state.has("Part-Goal", world.player, count=part_heartside_count))

    return events_added
