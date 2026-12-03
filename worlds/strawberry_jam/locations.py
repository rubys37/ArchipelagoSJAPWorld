from __future__ import annotations
from dataclasses import dataclass
import pkgutil
import pickle

from typing import TYPE_CHECKING

from BaseClasses import ItemClassification, Location
from .maps import Maps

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
    silver: int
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
    locations_added: dict[str, LocationData] = {}

    map_to_location = filter_locations_by_options(world)

    add_heart_to_clear = not world.options.randomize_required_hearts.value
    for region_name, locations in map_to_location.items():
        region = world.get_region(region_name)
        location_names = list()

        for location in locations:
            locations_added[location.name] = location

            # if the location is a clear AND we are not randomizing hearts, it goes down a separate pipeline.
            if not (location.clear and add_heart_to_clear):
                location_names.append(location.name)
                continue

            # heart pipeline: create the location, then create the heart item and place it at that location.
            map_data = world.full_map_data.enabled_maps[location.map_name]
            # there's 2 types of clears we do not want this set placement for. those are heartsides and prologue.
            if map_data.heartside or map_data.difficulty == 0:
                location_names.append(location.name)
                continue
            mw_location = StrawberryJamLocation(world.player, location.name, location.world_id, region)
            heart_name = Maps.convert(map_data.connecting_lobby, Maps.LOBBIES, Maps.HEARTS)
            mw_location.place_locked_item(world.create_item(heart_name))
            region.locations.append(mw_location)


        locations_str_to_ids = get_location_names_with_ids(location_names)
        region.add_locations(locations_str_to_ids, StrawberryJamLocation)

    return locations_added


def filter_locations_by_options(world: StrawberryJamWorld) -> dict[str, list[LocationData]]:
    """
    Filters locations by items and returns a list of locations mapped to the region name that they reside in.
    """
    location_types = {"berry": True,
                      "clear": True,
                      "cat": world.options.cat_sanity.value,
                      "gym": world.options.gym_sanity.value,
                      "silver": world.options.silver_sanity.value}

    # this just makes an empty list of LocationData for each region
    map_to_location: dict[str, list[LocationData]] = {map_data.name: list() for map_data in
                                                      world.full_map_data.enabled_maps.values()}

    for location in location_table.values():
        if location.map_name not in world.full_map_data.enabled_maps:
            continue

        if (location.berry or
                location.clear or
                (1 <= location.cat <= location_types["cat"]) or
                (location.gym and "gym" in location_types) or
                (1 <= location.silver <= location_types["silver"])
        ):
            map_to_location[location.map_name].append(location)
            continue

    return map_to_location


def create_heartside_goal(world: "StrawberryJamWorld") -> dict[str, list[str]]:
    """
    This creates the events required for heartside goals.
    """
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


