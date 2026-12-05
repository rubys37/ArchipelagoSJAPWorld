from dataclasses import dataclass
import pickle
import pkgutil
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
        sid = data["Map SID"]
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

    LOBBIES = [
        "Beginner Lobby",
        "Intermediate Lobby",
        "Advanced Lobby",
        "Expert Lobby",
        "Grandmaster Lobby"
    ]

    HEARTSIDES = [
        "Blueberry Bay",
        "Raspberry Roots",
        "Mango Mesa",
        "Starfruit Supernova",
        "Passionfruit Pantheon"
    ]

    HEARTS = [
    "Beginner Heart",
    "Intermediate Heart",
    "Advanced Heart",
    "Expert Heart",
    "Grandmaster Heart"
    ]

    LOBBY_DIFFICULTIES = [
        [1, 2, 3],
        [4, 5, 6],
        [7, 8, 9],
        [10, 11, 12],
        [13, 14, 15, 16],
    ]

    HEARTSIDE_DIFFICULTIES = [
        3,
        6,
        9,
        12,
        16
    ]

    def __init__(self):
        self._enabled_maps_set: set[MapData] = set()
        self._enabled_lobbies_set: set[MapData] = set()
        self._enabled_heartsides_set: set[MapData] = set()
        self._enabled_maps: dict[str, MapData] = {}
        self._enabled_lobbies: dict[str, MapData] = {}
        self._enabled_heartsides: dict[str, MapData] = {}
        self._enabled_difficulties: list[int] = list()


        # load maps
        pickled_item_data = pkgutil.get_data(__name__, "data/SJArchipelago_Tables - MapIDs.pickle")
        map_data = pickle.loads(pickled_item_data)
        self.map_data = {i: MapData.from_dict(j) for i, j in map_data.items()}

        self._set_enabled_maps_ran = False


    @staticmethod
    def convert(value: str | int, from_list: list, to_list: list):
        assert len(from_list) == len(to_list)
        index = from_list.index(value)
        return to_list[index]


    @staticmethod
    def _check_set_enabled_maps_ran(func):
        """
        The only purpose of this is to check if set_enabled_maps has been run. If not, then it raises an error.
        Just removes some duplicate code doing it as a decorator.
        """
        def inner(self, *args, **kwargs):
            if not self._set_enabled_maps_ran:
                raise AttributeError("set_enabled_maps not run!")
            result = func(self, *args, *kwargs)
            return result
        return inner


    @property
    @_check_set_enabled_maps_ran
    def enabled_maps(self) -> dict[str, MapData]:
        """
        Contains a list of all enabled maps, including heartsides and lobbies.
        """
        if len(self._enabled_maps) == 0:
            self._enabled_maps = {i.name: i for i in self._enabled_maps_set}
        return self._enabled_maps


    @property
    @_check_set_enabled_maps_ran
    def enabled_difficulties(self) -> list[int]:
        return self._enabled_difficulties


    @property
    @_check_set_enabled_maps_ran
    def enabled_lobbies(self) -> dict[str, MapData]:
        if len(self._enabled_lobbies) == 0:
            self._enabled_lobbies = {i.name: i for i in self._enabled_lobbies_set}
        return self._enabled_lobbies


    @property
    @_check_set_enabled_maps_ran
    def enabled_heartsides(self) -> dict[str, MapData]:
        if len(self._enabled_heartsides) == 0:
            self._enabled_heartsides = {i.name: i for i in self._enabled_heartsides_set}
        return self._enabled_heartsides


    def set_enabled(self, world: "StrawberryJamWorld"):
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
        enabled_lobbies_str = options.lobbies.value
        excluded_difficulties_from_lobbies = self._enabled_lobbies_to_excluded_difficulties(enabled_lobbies_str)
        excluded_difficulties.update(excluded_difficulties_from_lobbies)

        # add excluded difficulties from options
        excluded_difficulties.update({self.DIFFICULTY_COLOR_TO_INT[i] for i in options.exclude_difficulties.value})

        # convert the difficulties to maps
        excluded_maps.update(self._convert_difficulties_to_maps(excluded_difficulties))

        # exclude maps based on map exclusion options
        excluded_maps.update({self.map_data[i] for i in options.exclude_maps.value})

        # get enabled maps by subtracting excluded maps
        enabled_maps = self._excluded_maps_to_enabled_maps(excluded_maps)

        # set _enabled_difficulties - must occur before adding heartsides.
        enabled_difficulties = self._enabled_maps_to_enabled_difficulties(enabled_maps)
        self._enabled_difficulties = enabled_difficulties.copy()

        # add in heartsides to enabled maps and set _enabled_heartsides
        enabled_heartsides = self._enabled_lobbies_to_heartside(enabled_lobbies_str)
        self._enabled_heartsides_set = enabled_heartsides
        enabled_maps.update(enabled_heartsides)

        # add in lobbies to enabled maps and set _enabled_lobbies
        enabled_lobbies = {self.map_data[i] for i in enabled_lobbies_str}
        self._enabled_lobbies_set = enabled_lobbies
        enabled_maps.update(enabled_lobbies)

        # set _enabled_maps
        self._enabled_maps_set = enabled_maps

        # make properties accessible
        self._set_enabled_maps_ran = True


    def _enabled_lobbies_to_excluded_difficulties(self, enabled_lobbies: set[str]):
        excluded_difficulties = set()
        all_lobbies = set(self.LOBBIES)
        lobbies_to_exclude = all_lobbies - enabled_lobbies
        for lobby in lobbies_to_exclude:
            excluded_difficulties.update(set(self.convert(lobby, self.LOBBIES, self.LOBBY_DIFFICULTIES)))
        return excluded_difficulties


    def _convert_difficulties_to_maps(self, excluded_difficulties: set[int]) -> set[MapData]:
        maps_to_exclude = set()
        for mapdata in self.map_data.values():
            if mapdata.difficulty in excluded_difficulties:
                maps_to_exclude.add(mapdata)

        return maps_to_exclude


    def _excluded_maps_to_enabled_maps(self, excluded_maps: set[MapData]):
        """
        Adds enabled maps based on excluded maps. Specifically avoids adding heartsides and lobbies.
        """
        all_maps_set = set(self.map_data.values())
        enabled_maps = all_maps_set - excluded_maps

        # we need to filter out lobbies and heartsides
        enabled_maps = {i for i in enabled_maps if not i.lobby and not i.heartside}
        return enabled_maps


    def _enabled_lobbies_to_heartside(self, enabled_lobbies: set[str]) -> set[MapData]:

        # we need to disable heartsides where any difficulty is inactive.
        enabled_difficulties_naive: dict[str, list[int]] = {i: self.convert(i, self.LOBBIES, self.LOBBY_DIFFICULTIES) for i in enabled_lobbies}
        lobbies_with_heartside = {i: self.convert(i, self.LOBBIES, self.HEARTSIDE_DIFFICULTIES) for i in enabled_lobbies}

        for lobby, enabled_difficulties in enabled_difficulties_naive.items():

            # check if all difficulties from lobby are in enabled_difficulties:
            if set(enabled_difficulties).issubset(self._enabled_difficulties):
                continue

            # we know that a disabled difficulty exists now. we can remove the lobby from lobbies with heartside.
            lobbies_with_heartside.pop(lobby)

        # now we can use heartside difficulties to convert to heartsides.
        return {i for i in self.map_data.values() if i.heartside and i.difficulty in lobbies_with_heartside.values()}


    def _enabled_maps_to_enabled_difficulties(self, enabled_maps: set[MapData]) -> list[int]:
        enabled_difficulties_set = {i.difficulty for i in enabled_maps if not i.heartside}
        enabled_difficulties = list(enabled_difficulties_set)
        enabled_difficulties.remove(0)
        enabled_difficulties.sort()
        return enabled_difficulties


    def get_goal_maps(self, options: "StrawberryJamOptions") -> list[MapData]:
        if not self._set_enabled_maps_ran:
            raise ValueError("set_enabled_maps not run!")
        from .options import OptionsHelper
        goal_maps = []
        if options.goal_condition.value == options.goal_condition.option_heartside:
            goal_heartside = OptionsHelper.option_to_heartside[options.goal_heartside.value]
            try:
                goal_maps.append(self.enabled_maps[goal_heartside])
            except KeyError:
                # reinterpret error
                raise KeyError("Goal heartside not found in enabled maps. It is probably in the map veto list. Please fix your YAML.")

        elif options.goal_condition.value == options.goal_condition.option_all_heartsides:
            goal_maps.extend(self.enabled_heartsides.values())
        return goal_maps



