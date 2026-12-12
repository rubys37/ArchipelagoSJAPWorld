from __future__ import annotations
from dataclasses import dataclass
import pkgutil
import pickle

from typing import TYPE_CHECKING, Optional

from BaseClasses import ItemClassification, Location, Region
from .maps import Maps


if TYPE_CHECKING:
    from .world import StrawberryJamWorld


@dataclass
class SJLocationData:
    SID: str
    map_name: str
    name: str
    world_id: int
    berry: bool
    clear: bool
    silver: int
    golden: int
    cat: int
    gym: bool
    logic: list[str]

    def __hash__(self) -> int:
        return hash(self.SID)

    @classmethod
    def from_dict(cls, data: dict) -> SJLocationData:
        return SJLocationData(name=data["Human Readable Name"],
                              SID=data["Location ID"],
                              map_name=data["Map Name"],
                              world_id=data["APWorld Location ID"],
                              berry=data["Berry"],
                              clear=data["Clear"],
                              silver=data["Silver"],
                              golden=data["Golden"],
                              cat=data["Cat"],
                              gym=data["Gym"],
                              logic=data["Logic"])

    @property
    def group(self):
        if self.clear:
            return "Clears"
        if self.berry:
            return "Berrys"
        if self.silver:
            return "Silver Berries"
        if self.golden:
            return "Golden Berries"
        if self.cat != 0:
            return "Cats"
        if self.gym:
            return "Gyms"
        # if a location makes it here. what. i literally maintain the spreadsheet.
        raise LookupError(f"Location {self.name} failed getting a group.")


pickled_logic_data = pkgutil.get_data(__name__, "data/SJArchipelago_Tables - LocationLogic.pickle")
logic_table: dict[str, list[str]] = pickle.loads(pickled_logic_data)

pickled_location_data = pkgutil.get_data(__name__, "data/SJArchipelago_Tables - LocationIDs.pickle")
location_table_pickle: dict[str, dict[str, object]] = pickle.loads(pickled_location_data)

for location_primitive in location_table_pickle.values():
    location_primitive["Logic"] = logic_table[location_primitive["Human Readable Name"]]

location_table : dict[str, SJLocationData] = {i: SJLocationData.from_dict(j) for i, j in location_table_pickle.items()}


def get_location_groups() -> dict[str, set[str]]:
    location_groups: dict[str, set[str]] = {}
    for location in location_table.values():
        location_groups.setdefault(location.group, set()).add(location.name)
    return location_groups


class StrawberryJamLocation(Location):
    game = "Strawberry Jam"

    @classmethod
    def from_location_data(cls, location_data: SJLocationData, player: int, region: Optional[Region]) -> "StrawberryJamLocation":
        return cls(player, location_data.name, location_data.world_id, region)


def create_location_from_name(world: "StrawberryJamWorld", name: str):
    StrawberryJamLocation.from_location_data(location_table[name], world.player, None)


def create_regular_locations(world: "StrawberryJamWorld") -> dict[str, SJLocationData]:
    locations_added: dict[str, SJLocationData] = {}

    map_to_location = filter_locations_by_options(world)

    for region_name, locations in map_to_location.items():
        region = world.get_region(region_name)
        location_names = list()

        for location in locations:
            locations_added[location.name] = location
            location_names.append(location.name)
            mw_location = StrawberryJamLocation.from_location_data(location, world.player, region)
            region.locations.append(mw_location)


    return locations_added


def filter_locations_by_options(world: StrawberryJamWorld) -> dict[str, list[SJLocationData]]:
    """
    Filters locations by items and returns a list of locations mapped to the region name that they reside in.
    """
    location_types = {"berry": True,
                      "clear": True,
                      "cat": world.options.cat_sanity.value,
                      "gym": world.options.gym_sanity.value,
                      "silver": world.options.silver_sanity.value,
                      "golden": world.options.golden_sanity.value}

    # this just makes an empty list of LocationData for each region
    map_to_location: dict[str, list[SJLocationData]] = {map_data.name: list() for map_data in
                                                        world.full_map_data.enabled_maps.values()}

    for location in location_table.values():
        if location.map_name not in world.full_map_data.enabled_maps:
            continue

        if (location.berry or
                location.clear or
                (1 <= location.cat <= location_types["cat"]) or
                (location.gym and "gym" in location_types) or
                (1 <= location.silver <= location_types["silver"] or
                (3 <= location.golden <= location_types["golden"]))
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


