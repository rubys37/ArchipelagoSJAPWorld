import csv
import json
import pathlib


mapdatapy_header = """from dataclasses import dataclass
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
        return hash(self.SID)\n\n"""


def main():
    folder = pathlib.Path(__file__).parent.resolve()
    csv_path = folder / 'SJArchipelago_Tables - Map IDs.csv'
    with open(csv_path) as file:
        reader = csv.DictReader(file)
        data = [i for i in reader]

    mapdatapy = mapdatapy_header + "map_data = {\n"

    for i in data:
        i["Difficulty"] = int(i["Difficulty"])
        i["Lobby"] = bool(i["Lobby"])
        i["Heartside"] = bool(i["Heartside"])
        i["Gym"] = bool(i["Gym"])
        i["Main Map"] = bool(i["Main Map"])
        mapdatapy += f"""    "{i["Stylized Map Name"]}": MapData("{i["Map SID"]}", "{i["Stylized Map Name"]}", {i["Difficulty"]}, "{i["Difficulty Color"]}", {i["Heartside"]}, {i["Lobby"]}, {i["Gym"]}, {i["Main Map"]}, "{i["Connecting Lobby"]}"),\n"""

    mapdatapy += "}"
    mapsid_dict = {i["Map SID"]: i for i in data}

    # this goes to the client
    json_path = folder / 'SJArchipelago_Tables - MapIDs.json'
    with open(json_path, 'w') as file:
        json.dump(mapsid_dict, file, indent=3)

    # this goes to the apworld
    mapdatapy_path = folder / 'mapdata.py'
    with open(mapdatapy_path, "w") as file:
        file.write(mapdatapy)


if __name__ == '__main__':
    main()