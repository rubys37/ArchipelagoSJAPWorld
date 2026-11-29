from dataclasses import dataclass
import pickle
from pathlib import Path
from typing import TYPE_CHECKING
from Options import OptionError
if TYPE_CHECKING:
    from .world import StrawberryJamWorld
    from .options import StrawberryJamOptions


@dataclass
class MapData:
    SID: str
    name: str
    difficulty: int
    difficulty_name: str
    heartside: bool
    lobby: bool
    gym: bool
    main_map: bool
    connecting_lobby: str

    def __cmp__(self, other):
        if type(other) is not MapData:
            return False
        return self.SID == other.SID

    def __hash__(self) -> int:
        return hash(self.SID)

    @classmethod
    def from_dict(cls, data: dict):
        sid = data["Map File Name"]
        name = data["Stylized Map Name"]
        difficulty = data["Difficulty"]
        difficulty_name = data["Difficulty Color"]
        heartside = data["Heartside"]
        lobby = data["Lobby"]
        gym = data["Gym"]
        main_map = data["Main Map"]
        connecting_lobby = data["Connecting Lobby"]
        return cls(sid, name, difficulty, difficulty_name, heartside, lobby, gym, main_map, connecting_lobby)


class Maps:
    DIFFICULTY_COLOR_TO_INT = {
        "Beginner Green": 1,
        "Beginner Yellow": 2,
        "Beginner Red": 3,
        "Intermediate Green": 4,
        "Intermediate Yellow": 5,
        "Intermediate Red": 6,
        "Advanced Green": 7,
        "Advanced Yellow": 8,
        "Advanced Red": 9,
        "Expert Green": 10,
        "Expert Yellow": 11,
        "Expert Red": 12,
        "Grandmaster Green": 13,
        "Grandmaster Yellow": 14,
        "Grandmaster Red": 15,
        "Grandmaster Cracked Red": 16
    }

    LOBBY_TO_DIFFICULTY = {
        "Beginner": [1, 2, 3],
        "Intermediate": [4, 5, 6],
        "Advanced": [7, 8, 9],
        "Expert": [10, 11, 12],
        "Grandmaster": [13, 14, 15, 16],
    }

    DIFFICULTY_TO_LOBBY = {
        1: 'Beginner Lobby',
        2: 'Beginner Lobby',
        3: 'Beginner Lobby',
        4: 'Intermediate Lobby',
        5: 'Intermediate Lobby',
        6: 'Intermediate Lobby',
        7: 'Advanced Lobby',
        8: 'Advanced Lobby',
        9: 'Advanced Lobby',
        10: 'Expert Lobby',
        11: 'Expert Lobby',
        12: 'Expert Lobby',
        13: 'Grandmaster Lobby',
        14: 'Grandmaster Lobby',
        15: 'Grandmaster Lobby',
        16: 'Grandmaster Lobby'}

    HEARTSIDE_LOBBY_TO_DIFFICULTY = {
        "Beginner Lobby": 3,
        "Intermediate Lobby": 6,
        "Advanced Lobby": 9,
        "Expert Lobby": 12,
        "Grandmaster Lobby": 16,
    }

    DEFAULT_REQUIRED_HEARTS_FOR_HEARTSIDE = {
        "Beginner Heartside": 21,
        "Intermediate Heartside": 18,
        "Advanced Heartside": 25,
        "Expert Heartside": 29,
        "Grandmaster Heartside": 18
    }


    def __init__(self):
        self._enabled_maps: set[MapData]
        self._enabled_lobbies: set[MapData]
        self._enabled_difficulties: list[int] = []
        self._enabled_heartsides: set[MapData]

        # load maps
        map_ids_path = Path(__file__).parent.resolve() / "data" / "SJArchiepalgoTables - MapIDs.pickle"
        with open(map_ids_path, 'rb') as file:
            map_data = pickle.load(file)
        self.map_data = {i: MapData.from_dict(j) for i, j in map_data.items()}

        self._set_enabled_maps_ran = False

    @property
    def enabled_maps(self) -> dict[str, MapData]:
        if not self._set_enabled_maps_ran:
            raise AttributeError("set_enabled_maps not run!")
        return {i.name: i for i in self._enabled_maps}

    @property
    def enabled_difficulties(self) -> list[int]:
        if not self._set_enabled_maps_ran:
            raise AttributeError("set_enabled_maps not run!")
        return self._enabled_difficulties

    @property
    def enabled_lobbies(self) -> dict[str, MapData]:
        if not self._set_enabled_maps_ran:
            raise AttributeError("set_enabled_maps not run!")
        return {i.name: i for i in self._enabled_lobbies}

    @property
    def enabled_heartsides(self) -> dict[str, MapData]:
        if not self._set_enabled_maps_ran:
            raise AttributeError("set_enabled_maps not run!")
        return {i.name: i for i in self._enabled_heartsides}


    def set_enabled(self, world: StrawberryJamWorld):
        # this function is called in generate early. this needs to handle all of the map setup. here's what it does!
        # takes the list of enabled lobbies and inverts it to excluded lobbies.
        # takes a set of lobby names and converts them to difficulties to exclude.
        # takes the set of excluded difficulties in options and adds them to that set.
        # converts the set of excluded difficulties to MapData by iterating through every map.
        # adds in the maps to remove from options.
        # performs set subtraction to determine the enabled maps.
        # add in the lobby heartsides from enabled lobbies to the enabled maps
        # then, sets enabled maps, difficulties, and lobbies.
        excluded_difficulties = set()
        excluded_maps = set()
        options: StrawberryJamOptions = world.options

        # first, remove based on lobbies by adding to difficulties to exclude
        enabled_lobbies = options.lobbies.value
        excluded_difficulties_from_lobbies = self._enabled_lobbies_to_excluded_difficulties(enabled_lobbies)
        excluded_difficulties.update(excluded_difficulties_from_lobbies)

        # add excluded difficulties from options
        excluded_difficulties.update({self.DIFFICULTY_COLOR_TO_INT[i] for i in options.exclude_difficulties.value})

        # convert the difficulties to maps
        excluded_maps.update(self._convert_difficulties_to_maps(excluded_difficulties))

        # exclude maps based on map exclusion options
        excluded_maps.update({self.map_data[i] for i in options.exclude_maps.value})

        # get enabled maps by subtracting excluded maps
        enabled_maps = self._excluded_maps_to_enabled_maps(excluded_maps)

        # add in heartsides and set _enabled_heartsides
        enabled_heartsides = self._enabled_lobbies_to_heartside(enabled_lobbies)
        self._enabled_heartsides = enabled_heartsides
        enabled_maps.update(enabled_heartsides)

        # set _enabled_maps
        self._enabled_maps = enabled_maps

        # set _enabled_difficulties
        enabled_difficulties = self._enabled_maps_to_enabled_difficulties(enabled_maps)
        self._enabled_difficulties = enabled_difficulties.copy()

        # set _enabled_lobbies
        self._enabled_lobbies = {self.map_data[i] for i in enabled_lobbies}

        # checks
        self._check_enabled_maps_heartsides(world, enabled_maps)

        self._set_enabled_maps_ran = True

    def _enabled_lobbies_to_excluded_difficulties(self, enabled_lobbies: set[str]):
        excluded_difficulties = set()
        all_lobbies = set(self.LOBBY_TO_DIFFICULTY.keys())
        lobbies_to_exclude = all_lobbies - enabled_lobbies
        for lobby in lobbies_to_exclude:
            excluded_difficulties.update(set(self.LOBBY_TO_DIFFICULTY[lobby]))
        return excluded_difficulties

    def _convert_difficulties_to_maps(self, excluded_difficulties: set[int]) -> set[MapData]:
        maps_to_exclude = set()
        for mapdata in self.map_data.values():
            if mapdata.lobby:
                continue

            if mapdata.difficulty in excluded_difficulties:
                maps_to_exclude.add(mapdata)

        return maps_to_exclude

    def _excluded_maps_to_enabled_maps(self, excluded_maps: set[MapData]):
        all_maps_set = set(self.map_data.values())
        enabled_maps = all_maps_set - excluded_maps

        # we need to filter out lobbies and heartsides
        enabled_maps = {i for i in enabled_maps if not i.lobby and not i.heartside}
        return enabled_maps

    def _enabled_lobbies_to_heartside(self, enabled_lobbies: set[str]) -> set[MapData]:
        enabled_heartside_difficulties = {self.HEARTSIDE_LOBBY_TO_DIFFICULTY[i] for i in enabled_lobbies}
        return {i for i in self.map_data.values() if i.heartside and i.difficulty in enabled_heartside_difficulties}

    def _enabled_maps_to_enabled_difficulties(self, enabled_maps: set[MapData]) -> list[int]:
        enabled_difficulties = [i.difficulty for i in enabled_maps if not i.heartside]
        enabled_difficulties.sort()
        return enabled_difficulties

    def _check_enabled_maps_heartsides(self, world: StrawberryJamWorld, enabled_maps: set[MapData]):
        options = world.options
        enabled_heartsides = [i for i in enabled_maps if i.heartside]
        if len(enabled_heartsides) < 1 and (
            options.goal_condition.value == options.goal_condition.option_all_heartsides or
            options.goal_condition.value == options.goal_condition.option_final_heartside):
            raise OptionError("No enabled heartsides found. The goal set requires at least one enabled heartside.")

        if len(enabled_maps) < 1:
            raise OptionError("No enabled maps found.")

