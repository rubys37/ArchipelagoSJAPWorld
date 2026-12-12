from pathlib import Path
from os import rename, remove

import item_id_sheets.convert_csv as items
import location_id_sheets.convert_csv as locations
import map_id_sheets.convert_csv as maps
import logic_sheets.convert_csv as logic

items.main()
logic = logic.main()
locations.main(logic)
maps.main()

cwd = Path.cwd().resolve()

datafolder = cwd.parent.resolve()
itemdatafolder = datafolder / "itemdata.py"
locationdatafolder = datafolder / "locationdata.py"
mapdatafolder = datafolder / "mapdata.py"

itemdatapy = cwd / "item_id_sheets" / "itemdata.py"
locationdatapy = cwd / "location_id_sheets" / "locationdata.py"
mapdatapy = cwd / "map_id_sheets" / "mapdata.py"

remove(itemdatafolder)
remove(locationdatafolder)
remove(mapdatafolder)

rename(itemdatapy, itemdatafolder)
rename(locationdatapy, locationdatafolder)
rename(mapdatapy, mapdatafolder)