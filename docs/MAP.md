# The ancestor map

**If this is your archive,** tell your agent when a village is missing or in the wrong place: *"The map doesn't know Hallstatt. Add it."* The rest of this page is for the agent.

For any person, the map draws one line per ancestor: from birthplace, to where the child in the line was born, to place of death. It uses the birth and death places you already recorded.

## Writing places so the map finds them

Write places from small to large, with commas: `Camborne, Cornwall, England` or `Butte, Silver Bow County, Montana`. End with a US state or a country.

- A solid dot is a town the map knows. A hollow dot and a dashed line mean it knows only the county, state or country.
- Anyone with no usable place is listed under the map.

It knows most US, Canadian and European towns, larger towns everywhere else, US counties, and British and Irish counties.

## Adding a village

1. Find its latitude and longitude, for example on [OpenStreetMap](https://www.openstreetmap.org/).
2. Add a line to `tools/map_source/places_by_hand.txt`. The top of that file explains the codes:

   ```
   NY|sparta|42.65|-77.70
   EU|hallstatt|47.56|13.65
   MX_|tepatitlan|20.82|-102.76
   ```

3. Rebuild the map's data. This needs [Node.js](https://nodejs.org/):

   ```sh
   cd tools/map_source
   npm install --no-save world-atlas@2 us-atlas@3 all-the-cities@3 topojson-client@3 topojson-simplify@3
   node build.js
   cd ../..
   python3 tools/build_site.py
   ```

4. Commit `places_by_hand.txt` and `tools/map/places.js`.

## Known gaps

- `Georgia` always means the US state. For the country, add your towns by hand under `EU` and end the place with `Europe`.
- Outside North America, Britain and Ireland, provinces are mostly unknown, so a village there falls back to the centre of its country until you add it.
- Two villages with the same name in one region can't both be stored.
