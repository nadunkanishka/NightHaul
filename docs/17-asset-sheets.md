# 17. Asset sheets

[All guides](README.md)

The asset sheets show every model of the game, one page each. Use them to see what exists and what is still missing.

| Sheet | What is in it | Pages |
|-------|---------------|-------|
| [Vehicles](asset-sheets/Vehicles.pdf) | The [trucks and the tractor](03-truck-models.md), and the [trailers](14-trailer-models.md) | 13 |
| [Props](asset-sheets/Props.pdf) | The [cargo](15-cargo-models.md), with a page for each version of a load, and the [roadside props](19-roadside-props.md) | 37 |
| [Nature](asset-sheets/Nature.pdf) | The [trees, plants and rocks](13-nature-models.md) | 150 |
| [Roads](asset-sheets/Roads.pdf) | The [road tiles](18-road-tiles.md) | 26 |

Each page has:

- a picture of the front and one of the back
- the status: hit boxes, distance versions, and if it is in Unity, in a test scene or in a game scene
- the size, triangles, parts and materials
- where its files are, and when it last changed
- its tasks in the Notion tracker

The bookmarks of each PDF list every asset by name.

## Update the sheets

**Every pull request that adds or changes a model, or brings one into Unity, updates the sheets too.** They do not change by themselves.

1. Install PyMuPDF. You do this once per computer:

   ```
   pip install pymupdf
   ```

2. Make the Blender files of the nature models, if `Tools/Blender/build/Nature` is empty. It took about 7 minutes on our PC:

   ```
   & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P Tools/Blender/Nature/nature.py
   ```

   Do the same for the road tiles, if `Tools/Blender/build/Roads` is empty. That takes about 20 seconds:

   ```
   & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P Tools/Blender/Roads/roads.py
   ```

   And for the roadside props, if `Tools/Blender/build/Roadside` is empty. That takes about 10 seconds:

   ```
   & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P Tools/Blender/Roadside/roadside.py
   ```

3. Open `Tools/AssetSheets/assets.json`. Update the status of the tasks from Notion, and the date in `tasks_read_on`. Add a new truck, trailer, load or roadside prop under `assets`, with its title, a short text and its tasks.
4. Take the pictures. This takes a few minutes. To take only some, add the names of their Blender files at the end, such as `-- Truck_Dump_2Seat Cargo_Egg`.

   ```
   & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P Tools/AssetSheets/render.py
   ```

5. Make the PDFs:

   ```
   python Tools/AssetSheets/build.py
   ```

6. Look at the pages you changed, then commit the PDFs.

`build.py` stops and names the asset when a picture or an entry in `assets.json` is missing. The pictures stay in `Tools/AssetSheets/build`, which is not in Git, so the first time on a new computer you take all of them. After you remove or rename a model, delete that folder and take them all again.

A new kind of asset needs its folder in `render.py`, and a line in `SHEETS` and `FOLDERS` in `build.py`.
