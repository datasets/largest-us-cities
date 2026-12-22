St. Louis was the fourth-largest city in the United States in 1900 and had about 857,000 people in 1950. It now has about 278,000. This dataset lists the largest US cities at every census since 1790, 100 of them from 1840 on, with yearly estimates since 2020.

Updated annually, after the Census Bureau's new city estimates in May (see Upkeep).

## What stands out

- **Five big cities have lost more than half their people.** St. Louis, Detroit, Cleveland, Pittsburgh and Buffalo all peaked at the 1950 census and are now 53% to 68% smaller. Detroit has been growing again since 2022.
- **The top ten moved south and west.** Of the ten largest cities in 1900, only New York, Chicago and Philadelphia were still there in 2020. The other seven in 2020 were in Texas, California and Arizona.
- **Twelve cities had more than a million people in 2025**, against five in 1950. Fort Worth, Jacksonville and Austin have all passed a million since the 2020 census, while San Jose has slipped just below it.
- **Only five cities have been on the list at all 24 censuses:** New York, Philadelphia, Boston, Baltimore and Norfolk, Virginia.
- **Some cities grew by adding land.** Houston covered 17 square miles in 1910 and 640 in 2020. St. Louis had about 61 then and 62 now.

## Data

### data/census-top-100.csv

One row per census and city: `rank`, `city` and `state` as they are today, `population`, `land_area_sq_miles` (from 1910), `name_as_published` and the Census place code, `fips`. The first five censuses list every place of 2,500 people or more: 24 in 1790, 90 in 1830.

### data/annual-estimates.csv

Population on 1 July each year since 2020 for the cities that have ever been on the census list, plus five fast-growing ones that have joined the top 100 since. `rank` is among all US cities.

### data/cities.csv

One row for each of the 277 cities ever on the list: best rank, highest census count, latest estimate and, for places that no longer exist, the city that absorbed them.

DataHub's [city populations worldwide](https://datahub.io/core/population-city), from the United Nations, also covers US cities, but only for some years since 2000 and without ranks.

## Caveats

- **City limits, not metro areas.** Each count uses the borders of the time.
- **Mergers make sudden jumps.** New York went from 1.5 million in 1890 to 3.4 million in 1900 after taking in Brooklyn, until then the fourth-largest city. Philadelphia absorbed five of its neighbours on this list in 1854. Jacksonville, Nashville and Indianapolis jump in 1970, Columbus (Georgia) and Lexington by 1980, Augusta in 2000 and Louisville in 2010, after joining with their counties. For Nashville, Indianapolis and Louisville, the figures leave out towns inside the county that kept their own government.
- **Three merged cities differ from other Bureau tables.** Louisville's 2020 count adds two parts that the Bureau lists separately, 246,161 and 386,884. In its [2000 ranking](https://www.census.gov/data/tables/2000/dec/phc-t-05.html), Nashville (569,891), Indianapolis (791,926) and Augusta (199,775) are 1% to 4% higher than here, so Nashville is 22nd there and 25th here, and a few cities are one place higher here than there.
- **Missing means outside the top 100,** not empty. Yearly ranks leave out unincorporated places such as Arlington, so they can differ by one or two from the census ranks.
- **Not every place was a city.** Early lists include New England towns, boroughs and districts such as Northern Liberties, next to Philadelphia. From 1950 they include a few unincorporated places: Honolulu, Arlington (Virginia), Metairie (Louisiana) and Paradise (Nevada). Metairie and Paradise have no yearly estimates.
- **Honolulu's fall from 2000 to 2010 is a redrawn boundary**, and it is left out before 1960, when Hawaii was not yet a state. San Francisco is missing in 1850 because its returns burned.
- **Estimates are not counts.** The Bureau revises all years since 2020 with each release. A few figures before 1870 are its own later estimates too.

## Source and licence

Source: US Census Bureau. 1790 to 1990: [Population of the 100 Largest Cities and Other Urban Places in the United States](https://www.census.gov/library/working-papers/1998/demo/POP-twps0027.html) (Working Paper 27, 1998). 2000 to 2020: census counts from its [TIGERweb map service](https://tigerweb.geo.census.gov/arcgis/rest/services/Census2020/Places_CouSub_ConCity_SubMCD/MapServer), ranked here. Since 2020: [city and town population estimates](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/). Retrieved 22 December 2026; the downloads are in [`archive/`](https://github.com/datasets/largest-us-cities/tree/main/archive).

Licence: US public domain. US law says "Copyright protection under this title is not available for any work of the United States Government" ([17 U.S.C. 105](https://www.law.cornell.edu/uscode/text/17/105)). The Bureau asks to be credited: people working from its data "should cite the Census Bureau as the source of the original data only" ([citation policy](https://www.census.gov/about/policies/citation.html)). City names were matched across censuses by DataHub; the Bureau does not endorse this copy.

## Upkeep

Living: a [GitHub Actions workflow](https://github.com/datasets/largest-us-cities/blob/main/.github/workflows/update.yml) downloads the newest estimates in June, July and November. The census lists don't change until the 2030 count, which will need adding by hand. The build stops if ranks or peaks to 1990 disagree with the working paper's own summary tables, or if a city has no match. To refresh by hand, run `scripts/fetch.py` and then `scripts/build.py` (Python 3, standard library only).
