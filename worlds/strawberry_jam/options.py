from dataclasses import dataclass
from typing import TYPE_CHECKING
import logging

from Options import Toggle, Choice, Range, OptionGroup, PerGameCommonOptions, OptionSet, OptionError

if TYPE_CHECKING:
    from .world import StrawberryJamWorld


class GoalCondition(Choice):
    """
    The goal for the archipelago. Options:
    Heartside: Complete a specified heartside (specified below).
    AllHeartsides: Complete all enabled heartsides.
    """
    display_name = "Goal Condition"
    option_heartside = 0
    option_all_heartsides = 1
    default = option_heartside


class GoalHeartside(Choice):
    """
    Specify the goal heartside. Only affects anything if you have goal condition set to 'Heartside'.
    If you set this to a heartside from a lobby that has 0 playable maps, generation will fail.
    """
    display_name = "Goal Heartside"
    option_blueberry_bay = 0
    option_raspberry_roots = 1
    option_mango_mesa = 2
    option_starfruit_supernova = 3
    option_passionfruit_pantheon = 4
    default = option_mango_mesa


# i will add this option in a future version
# class RequiredHeartsForHeartside(Range):
    """
    Specify the number of hearts to unlock the heartsides.
    If this is set higher than the number of maps in the lobby and randomize required hearts is turned off, then this option will be overwritten with the max number of hearts in the lobby.
    Beginner has 21 hearts.
    Intermediate has 18 hearts.
    Advanced has 25 hearts.
    Expert has 29 hearts.
    Grandmaster has 18 hearts.
    """
    # display_name = "Required Hearts To Unlock Heartside"
    # range_start = 5
    # range_end = 50


class RequiredHeartsPercentage(Range):
    """
    Specify the percentage of hearts you need to acquire.
    If this is set higher than the 100 and 'randomize required hearts' is turned off, then this option will be overwritten with the max number of hearts in the lobby.
    Beginner has 21 hearts.
    Intermediate has 18 hearts.
    Advanced has 25 hearts.
    Expert has 29 hearts.
    Grandmaster has 18 hearts.
    These numbers are the baseline. The actual required hearts is the number of maps in the lobby that you have enabled.
    """
    display_name = "Required Hearts Percentage"
    range_start = 50
    range_end = 200
    default=100


class RandomizeRequiredHearts(Toggle):
    """
    Turn on heart items to unlock the required hearts for your heartside goal.
    If this setting is disabled, all required hearts will be at their normal locations (at the end of maps).
    For example, if Expert HS is your goal, then turning this setting on means required expert hearts will be placed in the item pool.
    Turning it off means that expert hearts will be placed at the end of expert maps.
    """
    display_name = "Randomize Required Hearts"


class Lobbies(OptionSet):
    """
    The lobbies that will be playable in the world. Options are:
    Beginner
    Intermediate
    Advanced
    Expert
    Grandmaster
    """
    display_name = "Lobbies to Include"
    valid_keys = {"Beginner Lobby", "Intermediate Lobby", "Advanced Lobby", "Expert Lobby", "Grandmaster Lobby"}
    default = {"Beginner Lobby", "Intermediate Lobby", "Advanced Lobby"}
    valid_keys_casefold = False


class ExcludeMaps(OptionSet):
    """
    The maps that you would like to exclude from the world. Enter any map name here.
    WARNING: Be careful not to disable too many maps, especially if you have vanilla item randomization on, as it may cause generation failures.
    """
    display_name = "Excluded Maps"
    valid_keys = {'Beginner Gym', 'Forest Path', "If my 'driveway' almost did you in...", 'Azure Caverns', 'Cassette Cliffs', 'Soap', 'Loopy Lagoon', 'Over the City', 'Troposphere', 'Switchtube Vista', 'Potential for Anything', 'A Gift From the Stars', 'Collapsing Skyline', 'Strawberry Orchard', 'Midnight Spire', 'paint', 'Seeing is Believing', 'Dropzle', 'Rose Garden', 'Treehive', 'The Squeeze', 'Coresaken City', 'Blueberry Bay',
                  'Intermediate Gym', 'Sleeping Under Stars', 'Square the Circle', 'Frosted Fragments', 'Deep Blue', 'Vertigo', 'EAT GIRL', 'Honeyzip Inc.', 'Temple of a thousand skies', 'In Filtration', 'Supernautica', 'Fifth Demension', 'Midnight Monsoon', 'Low-G Botany', 'The Tower', 'Pufferfish Transportation Co.', 'Sea of Soup', 'Construction Conundrum', 'Pointless Machines', 'Raspberry Roots',
                  'Advanced Gym', 'Sands of Time', 'Jellyfish Sanctum', 'Toggle Theory', 'Slime Time', 'Superstructure', 'Lethal Laser Laboratory', 'Starry Ruins', 'The Tower (XVI)', 'Starlight Station', 'Tectonic Trenches', 'Golden Dawn', 'Dusk City', 'Forest Rush', 'Synapse', 'Undergrowth', 'Lost Woods', 'Attack of the Clone', 'The Lab', "Belated Valentine's Day", 'Thinking With Portals', 'Bee Berserk', "Java's Crypt", 'Rightside-Down Cavern', 'Call of the Void', 'Raindrops on Roses', 'Mango Mesa',
                  'Expert Gym', 'A Change in Direction', 'Flying Battery', 'Skyline Usurper', 'Chromatic Complex', 'Fortress Fall', 'The Core Problem', 'Psychokinetic', "Garden of Khu'tara", 'Overgrown Linn', 'Clockwork', 'Plasma Reactor', 'Narrow Hollow', 'Hydroshock', 'FLOATING POINT', 'Storm Runner', 'Summit Down-Side', 'Time Trouble', 'Subway Neon', 'Hypnagogia', 'Meaningless Contraptions', 'Ethereal Ascension', 'Vinculum', 'Golden Alleyway', 'Mosaic Garden', 'System.InvalidMapException', 'Lunar Pagoda', 'Caper Cavortion', 'Madeline: The Bubble', 'Polaris', 'Starfruit Supernova',
                  'Grandmaster Gym', 'Superluminary', 'Belly of the Beast', 'World Abyss', 'Cycle Madness B-Side', 'Stellar Odyssey', '74', 'Shattersong', 'Ivory', 'summit', 'Pinball Purgatory', 'Cave of the Crimson Sky', 'The Solar Express', 'Flipside Cliffside', 'Lava Layer', 'kevintechspam.bin', 'Nelumbo', 'Drifting Deep', 'Fractured Iridescence', 'Passionfruit Pantheon'}


class ExcludeDifficulties(OptionSet):
    """
    The difficulties that you would like to exclude from the world.
    This is meant to give you more granular control if you would like to play, for example, some of GM lobby, but not GM cracked reds.
    If you would only like to play specific lobbies, select them in lobbies.
    If you would like to exclude heartsides, exclude them individually in Exclude Maps.
    Options are:
    Beginner [Green/Yellow/Red]
    Intermediate [Green/Yellow/Red]
    Advanced [Green/Yellow/Red]
    Expert [Green/Yellow/Red]
    Grandmaster [Green/Yellow/Red/CrackedRed]
    WARNING: Be careful not to disable too many maps, especially if you have vanilla item randomization on, as it may cause generation failures.
    """
    display_name = "Exclude Difficulties"
    valid_keys = {"Beginner Green", "Beginner Yellow", "Beginner Red",
                  "Intermediate Green", "Intermediate Yellow", "Intermediate Red",
                  "Advanced Green", "Advanced Yellow", "Advanced Red",
                  "Expert Green", "Expert Yellow", "Expert Red",
                  "Grandmaster Green", "Grandmaster Yellow", "Grandmaster Red", "Grandmaster Cracked Red"}
    default = frozenset()
    valid_keys_casefold = False


class RandomizeVanillaItems(Toggle):
    """
    Choose if you want to randomize vanilla items.
    Enabling this locks all vanilla items and requires you to get the associated item before unlocking the item.
    Generation note: This HIGHLY increases the chance of sphere 1 being heavily restricted, which means generation fails can occur, especially for solo games.
    Only use this setting if you are okay with that risk, or in big multiworlds.
    """
    display_name = "Randomize Vanilla Items"


class LogicDifficulty(Choice):
    """
    The difficulty of logic you want to enable:
    Intended: The logic that the map expects you to be able to do.
    Expert (planned): Movement up to expert difficulty is in logic.
    Grandmaster (planned): Movement up to grandmaster difficulty is in logic.
    Insane (planned): Movement beyond grandmaster difficulty is in logic.
    Assist Mode (planned): Movement requiring assist mode is in logic.
    """
    display_name = "Logic Difficulty"
    option_intended = 0


class MapRando(Choice):
    """
    Choose if you want to randomize map entrances.
    Map Rando is an option that randomizes the locations of entrances to maps. 
    For example, if both grandmaster lobby and beginner lobby are enabled, the entrance to Pinball Purgatory could be placed at the normal location to enter Azure Caverns.
    This will only randomize maps that are enabled.
    Options:
    None: All maps will be at their default locations.
    MainMaps: All enabled maps will be shuffled.
    Gyms: All enabled maps and gyms will be shuffled.
    Heartsides: All enabled maps and heartsides will be shuffled.
    GymsHeartsides: All enabled maps, gyms, and heartsides will be shuffled.
    """
    display_name = "Map Randomization"
    option_none = 0
    option_main_maps = 1
    option_gyms = 2
    option_heartsides = 3
    option_gyms_heartsides = 4
    default = option_main_maps


class CatSanity(Choice):
    """
    The difficulty of cats that you would like to include as location checks. Options are:
    Standard - Nothing crazy for whatever lobbies you are playing.
    Grandmaster - Add Supernautica, Vinculum, Psychokinetic Cats.
    mrrrowww - Add ALL cats!!!! Includes both Call of the Void, Summit Down-Side, and both Ivory Cats.
    WARNING: mrrrrp is INCREDIBLY difficult. ONLY use this setting if you have gotten these cats before.
    """
    display_name = "Catsanity"
    option_none = 0
    option_standard = 1
    option_grandmaster = 2
    option_mrrrowww = 3
    default = option_standard


class GymSanity(Toggle):
    """
    Whether to enable gym locations for enabled lobbies.
    There is a bug in the client that messes with dream blocks. If a location says is not in logic, then dont do it for the gym rooms.
    """
    display_name = "Gymsanity"


class SilverSanity(Choice):
    """
    The difficulty of silvers that you would like to include as locations checks. Options are:
    None
    Beginner[Green/Yellow/Red]
    Intermediate[Green/Yellow/Red]
    Advanced[Green/Yellow/Red]
    Expert[Green/Yellow/Red]
    Grandmaster[Green/Yellow/Red/CrackedRed]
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


@dataclass
class StrawberryJamOptions(PerGameCommonOptions):
    goal_condition: GoalCondition
    goal_heartside: GoalHeartside
    required_heart_percentage: RequiredHeartsPercentage
    randomize_required_hearts: RandomizeRequiredHearts
    lobbies: Lobbies
    exclude_maps: ExcludeMaps
    exclude_difficulties: ExcludeDifficulties
    map_rando: MapRando
    randomize_vanilla_items: RandomizeVanillaItems
    cat_sanity: CatSanity
    gym_sanity: GymSanity
    silver_sanity: SilverSanity


option_groups = [
    OptionGroup(
        "Goal Condition",
        [GoalCondition, GoalHeartside, RequiredHeartsPercentage, RandomizeRequiredHearts],
    ),
    OptionGroup(
        "Maps",
        [Lobbies, ExcludeMaps, ExcludeDifficulties, MapRando],
    ),
    OptionGroup(
        "Item and Locations",
        [RandomizeVanillaItems, CatSanity, GymSanity, SilverSanity]
    )
]

class OptionsHelper:
    option_to_heartside = {
        GoalHeartside.option_blueberry_bay: "Blueberry Bay",
        GoalHeartside.option_raspberry_roots: "Raspberry Roots",
        GoalHeartside.option_mango_mesa: "Mango Mesa",
        GoalHeartside.option_starfruit_supernova: "Starfruit Supernova",
        GoalHeartside.option_passionfruit_pantheon: "Passionfruit Pantheon"}

    @staticmethod
    def check_options(world: "StrawberryJamWorld"):
        options = world.options
        if options.required_heart_percentage.value > 100 and not options.randomize_required_hearts.value:
            logging.warning("Strawberry Jam: Required Heart Percentage set above 100 without randomizing required hearts. "
                            "Setting required hearts percentage to 100...")
            options.randomize_required_hearts.value = 100

        map_data = world.full_map_data
        enabled_heartsides = [i for i in map_data.enabled_maps.values() if i.heartside]
        if len(enabled_heartsides) < 1 and (
                options.goal_condition.value == options.goal_condition.option_all_heartsides or
                options.goal_condition.value == options.goal_condition.option_heartside):
            raise OptionError("No enabled heartsides found. The goal set requires at least one enabled heartside.")

        if len(map_data.enabled_maps) < 1:
            raise OptionError("No enabled maps found.")

        if options.goal_condition.value == options.goal_condition.option_heartside:
            goal_name = OptionsHelper.option_to_heartside[options.goal_heartside.value]
            if goal_name in options.exclude_maps.value:
                raise OptionError("Goal heartside found in veto list. Fix your yaml.")
            if goal_name not in world.full_map_data.enabled_heartsides or goal_name not in world.full_map_data.enabled_maps:
                raise OptionError("Goal heartside not enabled. Fix your yaml, or it might be ruby, who knows.")

        # TODO: add more options checks here. i cant be bothered rn.

