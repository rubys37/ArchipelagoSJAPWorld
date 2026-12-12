from pathlib import Path
import shutil

import item_id_sheets.convert_csv as items
import location_id_sheets.convert_csv as locations
import map_id_sheets.convert_csv as maps
import logic_sheets.convert_csv as logic

items.main()
logic = logic.main()
locations.main(logic)
maps.main()


datafolder = Path.cwd().parent.parent.resolve()
itemdatapy = Path.cwd().parent.resolve() / "item_id_sheets" / "itemdata.py"
locationdatapy = Path.cwd().parent.resolve() / "location_id_sheets" / "locationdata.py"
mapdatapy = Path.cwd().parent.resolve() / "map_id_sheets" / "mapdata.py"

shutil.move(itemdatapy, datafolder)
shutil.move(locationdatapy, datafolder)
shutil.move(mapdatapy, datafolder)