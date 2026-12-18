import csv
import pathlib
import json


def main():
    folder = pathlib.Path(__file__).parent.resolve()
    csv_path = folder / 'SJArchipelago_Tables - Logic Sheet.csv'
    with open(csv_path) as file:
        reader = csv.DictReader(file)
        location_logic = [i for i in reader if i["Location Name"]]

    required_items_dict = location_logic.copy()
    location_logic_dict = {}
    for location in required_items_dict:
        name = location.pop("Location Name")
        item_list = [i for i in location.values() if i]
        location_logic_dict[name] = item_list

    return location_logic_dict


if __name__ == '__main__':
    main()