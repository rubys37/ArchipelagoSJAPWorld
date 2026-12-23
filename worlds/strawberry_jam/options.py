from dataclasses import dataclass
from typing import TYPE_CHECKING
import logging

from Options import Toggle, DefaultOnToggle, Choice, Range, OptionGroup, PerGameCommonOptions, OptionSet, OptionError

if TYPE_CHECKING:
    from .world import StrawberryJamWorld
    from .maps import Maps


# GROUP: GOAL CONDITION
class GoalCondition(Choice):
    """
    The goal for this slot. Options:
    Heartside: Complete a specified heartside (specified below).
    AllHeartsides: Complete all enabled heartsides.
    """
    display_name = "Goal Condition"
    option_heartside = 0
    option_all_heartsides = 1
    default = option_heartside


class GoalHeartside(Choice):
    """
    Specify the goal heartside.
    Only affects generation if goal condition is set to 'Heartside'.
    Heartsides are disabled for any lobby that have excluded a difficulty from them.
    """
    display_name = "Goal Heartside"
    option_blueberry_bay = 0
    option_raspberry_roots = 1
    option_mango_mesa = 2
    option_starfruit_supernova = 3
    option_passionfruit_pantheon = 4
    default = option_mango_mesa


class RequiredHeartsPercentage(Range):
    """
    Specify the percentage of hearts needed to unlock the heartside.
    Setting this above 100 requires you to have "randomize required hearts" enabled
    (So that extra hearts can be shuffled into the itempool).
    Beginner has 21 hearts.
    Intermediate has 18 hearts.
    Advanced has 25 hearts.
    Expert has 29 hearts.
    Grandmaster has 18 hearts.
    The actual base required hearts is # maps that are enabled in the lobby.
    """
    display_name = "Required Hearts Percentage"
    range_start = 50
    range_end = 200
    default=100


class RandomizeRequiredHearts(DefaultOnToggle):
    """
    Randomize heart items required to unlock heartsides into the item pool.
    If disabled, all required hearts will be at their map clears.
    For example, disabling means that expert hearts will be given for expert map clears.
    If shuffle maps is on, maps that *connect to* expert lobby will have expert hearts, (ex).
    If shuffle maps including gyms is on, then one of the gym locations will have a heart for every enabled gym.
    """
    display_name = "Randomize Required Hearts"


# GROUP: MAPS
class Lobbies(OptionSet):
    """
    The lobbies that will be playable in the world. Options are:
    Beginner Lobby
    Intermediate Lobby
    Advanced Lobby
    Expert Lobby
    Grandmaster Lobby
    """
    display_name = "Lobbies to Include"
    valid_keys = {"Beginner Lobby", "Intermediate Lobby", "Advanced Lobby", "Expert Lobby", "Grandmaster Lobby"}
    default = {"Beginner Lobby", "Intermediate Lobby", "Advanced Lobby"}
    valid_keys_casefold = False


class ExcludeMaps(OptionSet):
    """
    The maps that you would like to exclude from the world.
    Enter any map/gym name here. Be careful not to disable too many maps.
    If under 5 maps are enabled, generation will fail to prevent fill errors.
    """
    display_name = "Excluded Maps"
    valid_keys = {"Beginner Gym", "Forest Path", "If my 'driveway' almost did you in...", "Azure Caverns", "Cassette Cliffs", "Soap", "Loopy Lagoon", "Over the City", "Troposphere", "Switchtube Vista", "Potential for Anything", "A Gift From the Stars", "Collapsing Skyline", "Strawberry Orchard", "Midnight Spire", "paint", "Seeing is Believing", "Dropzle", "Rose Garden", "Treehive", "The Squeeze", "Coresaken City", "Blueberry Bay",
                  "Intermediate Gym", "Sleeping Under Stars", "Square the Circle", "Frosted Fragments", "Deep Blue", "Vertigo", "EAT GIRL", "Honeyzip Inc.", "Temple of a Thousand Skies", "In Filtration", "Supernautica", "Fifth Dimension", "Midnight Monsoon", "Low-G Botany", "The Tower", "Pufferfish Transportation Co.", "Sea of Soup", "Construction Conundrum", "Pointless Machines", "Raspberry Roots",
                  "Advanced Gym", "Sands of Time", "Jellyfish Sanctum", "Toggle Theory", "Slime Time!", "Superstructure", "Lethal Laser Laboratory", "Starry Ruins", "The Tower (XVI)", "Starlight Station", "Tectonic Trenches", "Golden Dawn", "Dusk City", "Forest Rush", "Synapse", "Undergrowth", "Lost Woods", "Attack of the Clone", "The Lab", "Belated Valentine's Day", "Thinking With Portals", "Bee Berserk", "Java's Crypt", "Rightside-Down Cavern", "Call of the Void", "Raindrops on Roses", "Mango Mesa",
                  "Expert Gym", "A Change in Direction", "Flying Battery", "Skyline Usurper", "Chromatic Complex", "Fortress Fall", "The Core Problem", "Psychokinetic", "Garden of Khu'tara", "Overgrown Linn", "Clockwork", "Plasma Reactor", "Narrow Hollow", "Hydroshock", "FLOATING POINT", "Storm Runner", "Summit Down-Side", "Time Trouble", "Subway Neon", "Hypnagogia", "Meaningless Contraptions", "Ethereal Ascension", "Vinculum", "Golden Alleyway", "Mosaic Garden", "System.InvalidMapException", "Lunar Pagoda", "Caper Cavortion", "Madeline: The Bubble", "Polaris", "Starfruit Supernova",
                  "Grandmaster Gym", "Superluminary", "Belly of the Beast", "World Abyss", "Cycle Madness B-Side", "Stellar Odyssey", "74", "Shattersong", "Ivory", "summit", "Pinball Purgatory", "Cave of the Crimson Sky", "The Solar Express", "Flipside Cliffside", "Lava Layer", "kevintechspam.bin", "Nelumbo", "Drifting Deep", "Fractured Iridescence", "Passionfruit Pantheon"}


class ExcludeDifficulties(OptionSet):
    """
    The difficulties that you would like to exclude from the world.
    This is meant to give you more granular control if you would like to play.
    If you would only like to play specific lobbies, select them in lobbies.
    If you exclude any difficulty in a lobby, its lobby's heartside will NOT be playable.
    If you want to exclude a map without excluding its heartside, use exclude maps.
    Options are:
    Beginner [Green/Yellow/Red]
    Intermediate [Green/Yellow/Red]
    Advanced [Green/Yellow/Red]
    Expert [Green/Yellow/Red]
    Grandmaster [Green/Yellow/Red/CrackedRed]
    WARNING: Be careful not to disable too many maps to avoid generation failure.
    """
    display_name = "Exclude Difficulties"
    valid_keys = {"Beginner Green", "Beginner Yellow", "Beginner Red",
                  "Intermediate Green", "Intermediate Yellow", "Intermediate Red",
                  "Advanced Green", "Advanced Yellow", "Advanced Red",
                  "Expert Green", "Expert Yellow", "Expert Red",
                  "Grandmaster Green", "Grandmaster Yellow", "Grandmaster Red", "Grandmaster Cracked Red"}
    default = frozenset()
    valid_keys_casefold = False


class ShuffleMaps(Choice):
    """
    Choose if you want to randomize map entrances.
    Ex: Forest Path could be placed at the entrance to Pumber.
    (Forest Path takes on the difficulty of Pumber -> unlocking cracked GM unlocks forest path).
    This will only randomize maps that are enabled.
    Options:
    None: All maps will be at their default locations.
    MainMaps: All enabled maps will be shuffled.
    Gyms: All enabled maps and gyms will be shuffled.
    Note: Shuffling gyms requires gym sanity on!
    """
    display_name = "Shuffle Maps"
    option_none = 0
    option_main_maps = 1
    option_gyms = 2
    default = option_main_maps


# GROUP: PROGRESSION
class MapProgression(Choice):
    """
    Choose the method to unlock more maps:
    Options:
    Progressive Difficulty: Unlock maps by unlocking their difficulty (long)
    Progressive Lobby: Unlock maps by unlocking their lobby (medium)
    Unlock All: Unlock all maps initially (shorter, may lead to a more overwhelming world).
    """
    display_name = "Map Progression"
    option_progressive_difficulty = 0
    option_progressive_lobby = 1
    option_unlock_all = 2
    default = option_progressive_difficulty


class ExtraProgressionItems(Range):
    """
    Choose how many extra progressive difficulties/lobbies are in the itempool.
    This option does nothing if map progression = "Unlock All"
    You should keep this number at 1 or 2 if playing with map progression set to lobby.
    It is recommended to keep this option at least at 1.
    """
    display_name = "Extra Progression Items"
    range_start = 0
    range_end = 5
    default = 2


class ExtraHeartItems(Range):
    """
    Choose how many extra hearts you would like in the itempool.
    This option does nothing if "Randomize Required Hearts" is off.
    """
    display_name = "Extra Heart Items"
    range_start = 0
    range_end = 20
    default = 10


class VanillaItemsStartingPercentage(Range):
    """
    Choose if you want to start with a certain percentage of vanilla items.
    100(%) means you will start with all vanilla items.
    Setting lower than 100 means a percentage of vanilla items will be locked.
    """
    display_name = "Vanilla Items Starting Percentage"
    range_start = 0
    range_end = 100
    default = 100


class PlaceCommonItemsEarly(DefaultOnToggle):
    """
    If Dash Crystals, Double Dash Crystals, Coins, or Springs are in the itempool:
    Enabling this option places these early in the world.
    This can reduce the chance of generation failure.
    """
    display_name = "Place Common Items Early"


# GROUP: LOCATIONS
class LogicDifficulty(Choice):
    """
    The difficulty of logic you want to enable:
    Intended: The logic that the map expects you to be able to do.
    Expert (planned): Movement up to expert difficulty is in logic.
    Grandmaster (planned): Movement up to grandmaster difficulty is in logic.
    Insane (planned): Movement beyond grandmaster difficulty is in logic.
    Assist Mode (planned): Movement requiring assist mode is in logic.
    Note: Intended is the only logic difficulty currently implemented.
    This will be changed in future updates.
    """
    display_name = "Logic Difficulty"
    option_intended = 0
    default = option_intended


class CollectOnHeartsideComplete(DefaultOnToggle):
    """
    When completing the heartside for a lobby with this option, all location checks in the lobby will be sent out.
    Note: if shuffle maps is on, this completes locations randomized to be in the corresponding lobby.
    This interaction is not considered in logic (Due to APWorld Restrictions).
    """
    display_name = "Collect on Heartside Complete"


class CatSanity(Choice):
    """
    The difficulty of cats included as location checks. Options are:
    Standard - Nothing crazy for whatever lobbies you are playing.
    Grandmaster - Add Supernautica, Vinculum, Psychokinetic cats.
    mrrrowww - Add ALL cats!!!! Includes both Call of the Void, Summit Down-Side, and both Ivory Cats.
    WARNING: mrrrowww is INCREDIBLY difficult. ONLY use this setting if you have gotten these cats before.
    """
    display_name = "Catsanity"
    option_none = 0
    option_standard = 1
    option_grandmaster = 2
    option_mrrrowww = 3
    default = option_standard


class GymSanity(DefaultOnToggle):
    """
    Enables gym locations for enabled lobbies.
    """
    display_name = "Gymsanity"


class SilverSanity(Choice):
    """
    The difficulty of silvers that you would like to include as location checks.
    Includes all silvers at and below the difficulty selected.
    """
    display_name = "Silversanity"
    option_none = 0
    option_beginner_green = 1
    option_beginner_yellow = 2
    option_beginner_red = 3
    option_intermediate_green = 4
    option_intermediate_yellow = 5
    option_intermediate_red = 6
    option_advanced_green = 7
    option_advanced_yellow = 8
    option_advanced_red = 9
    option_expert_green = 10
    option_expert_yellow = 11
    option_expert_red = 12
    option_grandmaster_green = 13
    option_grandmaster_yellow = 14
    option_grandmaster_red = 15
    option_grandmaster_cracked_red = 16
    default = option_none


class GoldenSanity(Choice):
    """
    The difficulty of goldens you would like to include as location checks.
    Includes all goldens at or below selected difficulty.
    Goldens only appear in heartsides.
    """
    display_name = "Goldensanity"
    option_none = 0
    option_beginner_heartside = 3
    option_intermediate_heartside = 6
    option_advanced_heartside = 9
    option_expert_heartside = 12
    option_grandmaster_heartside = 16
    default = option_none


@dataclass
class StrawberryJamOptions(PerGameCommonOptions):
    # Goal Condition
    goal_condition: GoalCondition
    goal_heartside: GoalHeartside
    required_heart_percentage: RequiredHeartsPercentage
    randomize_required_hearts: RandomizeRequiredHearts

    # Maps
    lobbies: Lobbies
    exclude_maps: ExcludeMaps
    exclude_difficulties: ExcludeDifficulties
    shuffle_maps: ShuffleMaps

    # Progression
    map_progression: MapProgression
    extra_progression_items: ExtraProgressionItems
    extra_heart_items: ExtraHeartItems
    vanilla_items_starting_percentage: VanillaItemsStartingPercentage
    place_common_items_early: PlaceCommonItemsEarly

    # Locations
    logic_difficulty: LogicDifficulty
    collect_on_heartside_complete: CollectOnHeartsideComplete
    cat_sanity: CatSanity
    gym_sanity: GymSanity
    silver_sanity: SilverSanity
    golden_sanity: GoldenSanity


option_groups = [
    OptionGroup(
        "Goal Condition",
        [GoalCondition, GoalHeartside, RequiredHeartsPercentage, RandomizeRequiredHearts],
    ),
    OptionGroup(
        "Maps",
        [Lobbies, ExcludeMaps, ExcludeDifficulties, ShuffleMaps],
    ),
    OptionGroup(
        "Progression",
        [MapProgression, ExtraProgressionItems, ExtraHeartItems, VanillaItemsStartingPercentage, PlaceCommonItemsEarly]
    ),
    OptionGroup(
        "Locations",
        [LogicDifficulty, CollectOnHeartsideComplete, CatSanity, GymSanity, SilverSanity, GoldenSanity]
    ),
]

class OptionsHelper:
    option_to_heartside = {
        GoalHeartside.option_blueberry_bay: "Blueberry Bay",
        GoalHeartside.option_raspberry_roots: "Raspberry Roots",
        GoalHeartside.option_mango_mesa: "Mango Mesa",
        GoalHeartside.option_starfruit_supernova: "Starfruit Supernova",
        GoalHeartside.option_passionfruit_pantheon: "Passionfruit Pantheon"}

    @staticmethod
    def check_options(world: "StrawberryJamWorld") -> bool:
        """
        Checks the options.
        If any options are modified that necessitate regenerating the list of enabled_maps, returns false.
        If options checks succeed, returns true.
        This function should only return false on YAMLs that are made poorly.
        Also, worth nothing that maybe some of these checks can move to set_enabled_maps.
        I chose against that for now for organization.
        """
        map_data: "Maps" = world.full_map_data

        succeeded = True
        # check heartsides
        if len(map_data.enabled_heartsides) < 1 and (
                world.options.goal_condition.value == world.options.goal_condition.option_all_heartsides or
                world.options.goal_condition.value == world.options.goal_condition.option_heartside):
            raise OptionError("No enabled heartsides found. The goal in this yaml requires at least one enabled heartside.")

        # check if goal heartside is enabled
        if world.options.goal_condition.value == world.options.goal_condition.option_heartside:
            goal_name = OptionsHelper.option_to_heartside[world.options.goal_heartside.value]
            if goal_name in world.options.exclude_maps.value or goal_name not in world.full_map_data.enabled_heartsides:

                lobby_name = map_data.convert(goal_name, map_data.HEARTSIDES, map_data.LOBBIES)
                if len(map_data.get_enabled_maps_of_lobby(lobby_name)) >= 1:
                    logging.warning(f"Strawberry Jam: Goal heartside {goal_name} is in map exclusions, but the lobby has a map in it. "
                                    "Enabling the heartside. You should warn the player and ask if they want to fix their yaml...")
                    map_data.enabled_maps[goal_name] = map_data.map_data[goal_name]
                    map_data.enabled_heartsides[goal_name] = map_data.map_data[goal_name]
                else:
                    raise OptionError("Goal heartside not enabled. This could be because you excluded a difficulty in that lobby. "
                                      "Please Fix your yaml.")

        # check if excluded maps make up an entire difficulty and exclude it.
        enabled_difficulties = {i.difficulty for i in map_data.enabled_maps.values()}
        enabled_difficulties.remove(0)
        map_vetoed_difficulties = set(map_data.enabled_difficulties) - enabled_difficulties
        if len(map_vetoed_difficulties) != 0:
            succeeded = False
            logging.warning(f"Strawberry Jam: Map exclusions include all maps of difficulty(ies) {map_vetoed_difficulties}. "
                            "Setting excluded difficulties to include those difficulties...")
            for difficulty_color, difficulty_int in map_data.DIFFICULTY_COLOR_TO_INT:
                if difficulty_int not in map_vetoed_difficulties:
                    continue
                world.options.exclude_difficulties.value.add(difficulty_color)

        # check if excluded difficulties make up an entire lobby and exclude it.
        enabled_lobbies = set(map_data.DIFFICULTY_TO_LOBBY[difficulty] for difficulty in map_data.enabled_difficulties)
        difficulty_vetoed_lobbies = set(map_data.enabled_lobbies.keys()) - enabled_lobbies
        if len(difficulty_vetoed_lobbies) > 1:
            succeeded = False
            logging.warning(f"Strawberry Jam: Difficulty exclusions include all difficulties of lobby(ies) {difficulty_vetoed_lobbies}. "
                            "Setting enabled lobbies to include those lobbies...")
            for lobby in difficulty_vetoed_lobbies:
                world.options.lobbies.value.discard(lobby)

        # check if all gyms are disabled when gymsanity is active or mapshuffle gym is on
        active_gyms = {i for i in map_data.enabled_maps.values() if i.gym}
        if world.options.shuffle_maps.value >= world.options.shuffle_maps.option_gyms and len(active_gyms) == 0:
            succeeded = False
            logging.warning(f"Strawberry Jam: Map exclusions include all gyms, but shuffle gyms is turned on. "
                            "Setting shuffle maps to main maps...")
            world.options.shuffle_maps.value = world.options.shuffle_maps.option_main_maps

        if world.options.gym_sanity.value == 1 and len(active_gyms) == 0:
            succeeded = False
            logging.warning(f"Strawberry Jam: Map exclusions include all gyms, but gymsanity is turned on. "
                            "Setting gymsanity to false...")
            world.options.gym_sanity.value = 0

        # theres an obscure interaction that happens when gymsanity is off, randomize required hearts is off,
        # and shuffle maps is on gyms, and there are active gyms and 2 gyms randomize into the same lobby.
        # i will force gymsanity on if gym shuffle is on and randomize required hearts is off.
        if (world.options.gym_sanity.value == 0 and world.options.shuffle_maps.value >= world.options.shuffle_maps.option_gyms and
            not world.options.randomize_required_hearts.value):
            if len(active_gyms) == 0:
                raise OptionError(f"So. you put gym sanity off, or it was forced off by your settings. "
                                  f"Then, you put shuffle maps to gyms. and set randomize hearts local. "
                                  f"And also you excluded every gym. "
                                  f"Fix yourself, and then please fix your yaml. ")

            logging.warning(f"Strawberry Jam: Gym sanity off, shuffle maps on gyms, randomize required hearts off. "
                            f"This would cause an error when trying to add a heart to a gym location. "
                            "Forcing gymsanity to true... "
                            "YOU SHOULD TELL THE PLAYER ABOUT THIS, ask if they want to fix the yaml.")
            world.options.gym_sanity.value = 1

        # check required hearts percent to make sure that logic doesnt expect more hearts than exist.
        if world.options.required_heart_percentage.value > 100 and not world.options.randomize_required_hearts.value:
            logging.warning(
                "Strawberry Jam: Required Heart Percentage set above 100 without randomizing required hearts. "
                "Setting required hearts percentage to 100...")
            world.options.required_heart_percentage.value = 100

        return succeeded

