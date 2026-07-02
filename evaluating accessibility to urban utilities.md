

## Evaluating accessibility to urban utilities

**What.** [what the end products look like and their main features]
This exercise will calculate the accessibility of different locations within an urban area to utilities (or
Points of Interest - POIs) of different types, e.g. healthcare, financial services, schools, and
recreational venues. Accessibility can be measured by metrics including but not limited to
- travel time to the nearest utility
- number of POIs within a maximum travel time (e.g. 15-minute walk)
- number of POIs within a geographical radius (e.g. 2 km)
An urban area can be a district or a province/city, divided into a grid of hexagons for which the
accessibility metrics are calculated and visualised on an interactive web map.

**Why.** [use cases and/or pain points that the products aim to solve]
Such an interactive web map of accessibility to utilities of an urban area will be a valuable resource
that provides quantifiable evidence to urban planners and/or service providers to locate
under-serviced locations. When combined with key demographic attributes (if available) such as
population by age group, income (individuals and households), household type (e.g. with young kids),
and education level, the insight of the impacted demographic cohorts at these locations helps device
more appropriate policies (form urban planning perspectives) or business strategies (from investment
decision perspectives).

**How.** [outlines of methodologies or techniques to be used and data sources required]
The exercise includes the following key steps
- Scrape or acquire geolocation data of urban utilities within an urban area.
- Generate a hexagonal grid to cover the urban area of interest.
- Calculate the accessibility metrics from each hexagon to the POIs using APIs from a maps
service such as Google Maps or Vietmap.
- Display the accessibility metrics and demographic attributes (if available) on a web map or
other visualisation tools
- Build and publish the visualisations on a data app

This folder has sample codes and all required data for (i) calculating accessibility metrics from over
18,000 hexagons to over 15,000 POIs within HCMC using Vietmap’s Maps API, and (ii) visualising the
metrics on an interactive web map using Folium. The metrics include number of POIs within a
15-minute walk, walk time to the nearest POI, and number of POIs within a 2-km radius. This
repository has the sample codes that publish the above visualisations to a web app using Streamlit.
Some helpful references are below.
- Outscraper’s API for scraping Google Maps data (freemium)
- H3 library for generating a hexagonal grid (free)
- Vietmap’s Maps API for routing (freemium)
- Folium for building interactive web maps of geospatial data (free)
- Streamlit for building and publishing data apps (free)

**When.** [time estimates if possible]
Replicating the sample codes for calculating accessibility metrics, visualising them, and publishing
them on a web app for a new urban area (e.g. in Bình Dương) would be fairly straightforward and
quick (1-2 month FTE). Acquiring geolocation data of POIs would be the most time-consuming (and
costly) part.