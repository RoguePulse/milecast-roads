# Milecast road data

Builds the road map the [Milecast](https://milecastweather.com) app uses for its own
turn-by-turn directions. The routing engine ([Valhalla](https://github.com/valhalla/valhalla))
runs on the phone; this repo only prepares the data it reads.

1. Downloads the latest [OpenStreetMap](https://www.openstreetmap.org/copyright) extract from Geofabrik.
2. Keeps roads, ferries, turn restrictions and state borders.
3. Builds Valhalla routing tiles (cars, trucks, motorcycles; no footpaths or bike paths).
4. Gzips each tile and publishes them as plain files at `roads.milecastweather.com`.

The phone fetches only the tiles along each trip and keeps them.

Runs by itself on the 3rd of each month (whole US). Run **Actions → Build road data → Run workflow**
with `test` for a quick four-state build.

## Website

`website/` is milecastweather.com. Any change to it goes live by itself (Actions → Put the website online).

Map data © OpenStreetMap contributors, available under the
[Open Database License](https://opendatacommons.org/licenses/odbl/).
