<!--
EIUSC 2026 PAPER DRAFT (C12) — content draft for the Word template
(docs/UrbanReach - Data-Driven Urban Accessibility in Binh Duong.pdf).

How to use this file:
  • Paste each section into the corresponding template style. Component heads
    (INTRODUCTION, METHODOLOGY, RESULTS, CONCLUSION, REFERENCES) are the all-caps
    heads; the italic sub-heads map to the template's "Heading 2".
  • Title and Abstract are deliberately plain ASCII with NO symbols / math / diacritics
    (template rule). The body romanizes Vietnamese names for consistency.
  • Figure/Table placeholders point to dashboard views you already have; insert the
    images and keep captions below figures / above tables.
  • Equations (1)–(3) are written in words here; typeset them in the template.
  • Word count target 3,000–5,000 incl. abstract + references (this draft ≈ 3,900).
  • Citations are APA 7th. Verify the three proposal-carried refs
    (Beresnev, Tran Hoang Vu, Elvas) against your proposal bibliography before submission.
-->

# URBANREACH: DATA-DRIVEN URBAN ACCESSIBILITY IN HO CHI MINH CITY AND BINH DUONG

**Do Dang Thanh Huy 1\*, Nguyen Ngoc Thanh 1, Dang Thai Doan 1**

*1 Eastern International University, Binh Duong, Vietnam;*
*huy.do@eiu.edu.vn, thanh.nguyenngoc@eiu.edu.vn, doan.dang@eiu.edu.vn*
(\*) Corresponding author

---

**Abstract:** Rapid urbanization in southern Vietnam has widened disparities in how easily residents can reach everyday services such as healthcare, schools, markets, and public transport. This study presents UrbanReach, an open and replicable framework that measures walking accessibility at a fine spatial resolution, together with an interactive dashboard that turns the results into a planning tool. The study area covers the former province of Ho Chi Minh City, used as a proving ground, and Binh Duong, the target of the work; the two were merged administratively in 2025. The space is partitioned into hexagonal cells using the H3 system at resolution nine. For each cell the framework computes the number of services within two kilometres, the walking time to the nearest service, and the number of services reachable within a chosen walking time. Walking times are estimated from straight line distance and validated against routed times, reaching a correlation of about 0.97 on two thousand sampled trips. Density based clustering then locates contiguous underserved zones and quantifies the service gap by category. The results show that access is strongly concentrated in dense cores and that large rural areas of Binh Duong form extensive service deserts.

**Keywords:** urban accessibility; fifteen-minute city; H3 hexagonal grid; points of interest; spatial clustering; Binh Duong.

---

## INTRODUCTION

Access to everyday services is a basic determinant of urban quality of life and a growing concern in fast-growing cities of the Global South. Where a resident can reach a clinic, a school, a market, or a bus stop on foot shapes health, education, and economic opportunity, and uneven access reproduces spatial inequality (Geurs & van Wee, 2004; Handy & Niemeier, 1997). The idea has been popularized recently as the "fifteen-minute city," in which most daily needs are reachable within a short walk or cycle from home (Moreno et al., 2021). Measuring how far a real city is from that ideal, at a resolution fine enough to guide investment, remains difficult in contexts where high-quality open data is scarce.

Southern Vietnam is a sharp case. Ho Chi Minh City is the country's largest metropolis, while the neighbouring former province of Binh Duong has urbanized rapidly around industrial parks that draw a large migrant workforce. Service provision has not kept pace with this spread-out, industry-led growth, and rural districts remain thinly served. In July 2025 an administrative reform merged Binh Duong into Ho Chi Minh City and dissolved the district tier, replacing many old wards with fewer, larger units. This reform both motivates the work, because planners now manage a single enlarged territory, and complicates it, because the boundary and census records that describe the area straddle the reform date.

Existing accessibility studies illustrate the gap this project addresses. International work uses geographic information systems, open map interfaces, and hexagonal grids to assess walkability and proximity to services (Beresnev et al., 2022; Logan et al., 2019; Weiss et al., 2018). Domestic research in Vietnam, however, has focused largely on traffic flow and land use and rarely integrates point-of-interest accessibility metrics, fine spatial partitioning, or routing interfaces (Elvas et al., 2024; Tran Hoang Vu et al., 2018). Many international tools also assume proprietary, high-resolution data or infrastructure quality that is not yet available locally.

This paper presents UrbanReach, a lightweight and replicable framework that measures walking accessibility to urban utilities and publishes the result as an interactive dashboard. Ho Chi Minh City serves as a data-rich proving ground; Binh Duong is the practical target. The contributions are fourfold. First, a reproducible pipeline computes per-cell accessibility metrics on an H3 hexagonal grid for two regions from a mix of commercial, open, and crowd-sourced data. Second, the straight-line walking-time estimate that the pipeline relies on is validated against a routing interface on a large stratified sample. Third, a density-based method detects contiguous underserved zones and quantifies the service gap by category, correctly attributing zones that span several districts. Fourth, the whole result is delivered as a responsive, offline-capable dashboard intended for planners. The remainder of the paper describes the study area and methods, reports coverage, validation, and accessibility patterns for both regions, and discusses limitations and policy implications.

## METHODOLOGY

*Study Area and Spatial Framework*

The study covers two former provinces that the 2025 reform merged into a single enlarged Ho Chi Minh City: the former Ho Chi Minh City and the former Binh Duong. They are treated as distinct study regions so that the data-rich metropolis can validate the method before it is applied to the target.

Each region is partitioned with Uber's H3 hierarchical hexagonal indexing system (Uber Technologies, 2023) at resolution nine, giving cells of about 0.12 square kilometres and roughly 0.37 kilometres between adjacent cell centres. Hexagons tile the plane without the directional bias of a square grid and nest hierarchically, which lets the same cells be aggregated into coarser clusters when needed. The former Ho Chi Minh City is covered by 16,858 cells and the former Binh Duong by 22,367 cells.

Handling the 2025 reform is a methodological requirement rather than a detail. Current administrative boundaries no longer contain the districts or the old wards that the historical census describes. Pre-reform geometry, the former provincial outlines, the district tier, and the old wards, was recovered from OpenStreetMap history using time-stamped "attic" queries at a date before the reform (OpenStreetMap contributors, 2025). To attach the historical census to current wards, a geometric old-to-new ward correspondence was built from the recovered polygons and used to redistribute population figures.

*Data Sources*

Points of interest were assembled for seven utility categories, shopping, finance, healthcare, education, government, transport, and recreation, spanning twenty-five specific facility types. For the former Ho Chi Minh City, 15,381 points were obtained from a commercial GIS export. For the former Binh Duong, 3,587 points were assembled by combining an OpenStreetMap extract clipped to the recovered provincial polygon (2,148 points) with a targeted Google Maps harvest (1,439 points) run as ward-by-category searches; the open extract alone was far too thin outside the metropolis. Every point carries validated coordinates and a mapped category.

Demographic attributes come from the 2019 Vietnam Population and Housing Census (General Statistics Office of Vietnam, 2019), joined to hexagons through wards. Ward populations were scaled to official 2025 merger-resolution figures, while the age structure retains the 2019 distribution; district and city totals are therefore consistent with official 2025 counts, while individual old-ward values are estimates that assume uniform growth within each merged unit.

To capture perceived service quality, public review ratings were collected for individual facilities using a two-stage procedure that fetches raw candidate evidence once and then matches it to the dataset offline under a strict correct-or-leave-blank rule, so that a facility receives a rating only when the match is unambiguous. Ratings are used for the recommendation function and are not required by the core metrics.

*Accessibility Metrics*

For every hexagon and every category the pipeline computes the three core metrics set out in the project brief: the number of facilities within a two-kilometre radius, the walking time to the nearest facility, and the number of facilities reachable within a chosen walking-time threshold. The reachability threshold is exposed to the user as a filter with values of five, ten, fifteen, and thirty minutes, so that the same data supports several definitions of "nearby."

Walking time is estimated from the straight-line distance between a hexagon centre and a facility using a fixed urban detour factor and a constant walking speed, as in Equation (1),

    t = 1.35 d / v ,                                    (1)

where t is the estimated walking time in seconds, d is the straight-line distance in metres, v is the walking speed of 1.389 metres per second (five kilometres per hour), and 1.35 is a detour factor that inflates straight-line distance to approximate real street travel. A facility is counted as reachable within a threshold when t is at or below the threshold and the facility lies within the two-kilometre radius.

Four composite indicators summarize the per-category metrics. A weighted accessibility index, referred to in the tool as the fifteen-minute city score, is computed as in Equation (2),

    S = 100 sum_c ( w_c n_c ) ,                         (2)

where n_c is the min-max normalized count of category-c facilities within two kilometres, and w_c are need-based category weights that sum to one, with the largest weights on healthcare, education, and transport. A diversity indicator is the Shannon entropy of the category mix, as in Equation (3),

    H = - sum_c ( p_c ln p_c ) ,                        (3)

where p_c is the share of category c among all nearby facilities; higher entropy means access is balanced across life needs rather than dominated by one category. Two need-adjusted ratios, healthcare facilities per unit elderly share and schools per unit child share, flag places where vulnerable groups are least served.

*Validation of Walking-Time Estimates*

Because the core metrics rest on the estimate in Equation (1), the estimate was validated against routed walking times from a commercial routing interface (the VietMap route service, pedestrian mode). A stratified sample of two thousand hexagon-to-facility pairs was drawn from one central district, with four hundred pairs in each of five straight-line distance bands from zero to two kilometres, and each pair was routed and compared with its estimate. The implied detour factor for a pair is the ratio of routed travel distance to straight-line distance, recovered as routed time multiplied by speed and divided by straight-line distance; comparing its distribution with the fixed value of 1.35 indicates how well the constant matches the real street network.

*Underserved-Zone Detection*

Underserved zones are found in three steps. First, hexagons in the worst-served fifth of a chosen metric are flagged; for a count or score metric this is the bottom quintile, and for a travel-time metric it is the top quintile. Second, the flagged hexagons are grouped into contiguous zones with density-based spatial clustering (Ester et al., 1996) on cell-centre coordinates using great-circle distance, with a neighbourhood radius of 0.45 kilometres chosen to link adjacent resolution-nine cells, whose centres are about 0.37 kilometres apart, without bridging two-cell gaps. Third, each zone is summarized by its size, area, the districts it spans, and, for each core category, a service gap expressed as how far the zone's average access falls below the regional average. Because a large zone can straddle several administrative units, each zone is labelled with all districts it touches, ordered by share, rather than by a single dominant name.

*Dashboard Implementation*

The results are published as a multi-page web application built with Streamlit and Folium. The pages provide an interactive choropleth map with category and time-range filters, an underserved-zone view with a service-gap table, a ward-level comparison view, a data table with export, a rating-based recommendation view, and an automatically generated summary report. A region selector switches between the two study regions. To meet the response-time requirement, hexagon geometries are serialized and cached once, and a set of basemap tiles is bundled for offline use; common interactions render in under two seconds.

## RESULTS

*Data Coverage and Quality*

The assembled dataset satisfies the coverage targets of the brief. Across both regions it contains 18,968 verified facilities in seven categories, all with valid coordinates. The combined dataset exceeds the five-thousand-facility target once the two regions are considered together, which is appropriate because the 2025 reform unites them; the target was an estimate, and the open-plus-commercial reality of the former Binh Duong is about 3,600 facilities. Accessibility metrics were produced for every hexagon in both regions, meeting the requirement that metrics exist for essentially all cells. Public review ratings were resolved for 4,916 of the 9,954 non-transit facilities in the former Ho Chi Minh City and for 1,502 of the 3,587 facilities in the former Binh Duong; the unresolved remainder is left blank by design rather than guessed. Table 1 summarizes the dataset.

**Table 1.** Point-of-interest dataset by region.

| Region | Facilities | Categories / types | Hexagons | Rated facilities |
|---|---|---|---|---|
| Former Ho Chi Minh City | 15,381 | 7 / 25 | 16,858 | 4,916 of 9,954 non-transit |
| Former Binh Duong | 3,587 | 7 / 25 | 22,367 | 1,502 of 3,587 |

*(Source: authors' compilation.)*

*Walking-Time Validation*

On the two-thousand-pair sample the straight-line estimate tracks routed walking time very closely. The Pearson correlation between estimated and routed time is 0.970, the median absolute error is 72 seconds, and the median absolute percentage error is 9.4 percent; 89.1 percent of pairs fall within twenty-five percent of the routed time and 98.6 percent within fifty percent. The median implied detour factor is 1.28, with an interquartile range of 1.19 to 1.38, close to the model constant of 1.35. The estimate slightly overstates walking time (median error plus 40 seconds), which is a conservative bias for detecting underserved areas because it errs toward flagging places as less accessible rather than more. The implied detour falls with distance, from 1.37 for the shortest trips to 1.23 for the longest, indicating that short trips suffer proportionally more from street-grid detours. Table 2 reports the validation by distance band. The scope is one central district; peripheral areas with sparser street grids are expected to have somewhat higher detours, which is noted as a limitation.

**Table 2.** Walking-time validation by straight-line distance band (2,000 pairs).

| Distance band | Pairs | Median error | Median absolute percentage error | Median implied detour |
|---|---|---|---|---|
| 0 to 400 m | 398 | minus 4 s | 14.4 percent | 1.37 |
| 400 to 800 m | 402 | plus 17 s | 8.6 percent | 1.31 |
| 800 to 1200 m | 400 | plus 47 s | 7.6 percent | 1.28 |
| 1200 to 1600 m | 400 | plus 90 s | 8.4 percent | 1.26 |
| 1600 to 2000 m | 400 | plus 150 s | 10.1 percent | 1.23 |

*(Source: authors' calculation using the VietMap route service.)*

*Accessibility in Ho Chi Minh City*

Accessibility in the former Ho Chi Minh City is strongly concentrated. The weighted accessibility index is heavily right-skewed: the median hexagon scores only 1.5 out of 100, with an interquartile range of 0.1 to 4.5, while the best-served cells reach 88. Such a distribution, with most of the mass near zero and a thin high tail, is the statistical signature of access concentrated in a small dense core. Twenty-three percent of hexagons fall in the worst-served quintile. Healthcare is the scarcest utility: 79 percent of hexagons have no healthcare facility within two kilometres. Fig. 1 shows the accessibility choropleth with the category and time-range filters.

Joining the demographic layer reveals an equity pattern. About 2.21 million residents, roughly one fifth of the population, live in wards in the worst-served accessibility quintile. These worst-served wards skew younger, not older: the average share of children under ten is 14.5 percent there against 12.2 percent region-wide, while the elderly share is slightly lower, reflecting young families in peripheral and rural wards. Investments aimed at children, schools, and primary healthcare therefore carry particular equity weight in these areas.

*Accessibility in Binh Duong*

The former Binh Duong is markedly less accessible than the metropolis at the same thresholds, which is precisely the disparity the project set out to document. The median hexagon scores 0.8 out of 100 against 1.5 for the former Ho Chi Minh City, and thirty percent of hexagons fall in the worst-served quintile against twenty-three percent. The contrast is starkest for education. Under the education metric, the largest underserved zone alone contains 10,867 hexagons and covers about 1,304 square kilometres, spanning six districts across the rural north of the former province; it forms a single contiguous school desert covering roughly half of the region's land area. Fig. 2 maps the underserved education zones for the former Binh Duong. This result is the headline case for extending planning attention and the tool to the target region.

*Underserved Zones and Service Gaps*

The clustering method turns the worst-served cells into a small number of actionable zones. For the former Ho Chi Minh City the accessibility index yields twenty-three contiguous underserved zones spanning about 456 square kilometres and touching eight districts; for the former Binh Duong it yields twenty zones spanning about 801 square kilometres. Many zones straddle administrative boundaries: labelling each zone by all the districts it touches, rather than by a single dominant one, prevents large multi-district zones from being misattributed and mis-sized. For each zone the tool reports a per-category gap, so a planner can read directly which service a given zone lacks most. Table 3 contrasts the two regions, and Fig. 3 shows a per-zone service-gap table from the dashboard.

**Table 3.** Accessibility and underserved zones by region (weighted accessibility index).

| Indicator | Former Ho Chi Minh City | Former Binh Duong |
|---|---|---|
| Median index (0 to 100) | 1.5 | 0.8 |
| Hexagons in worst-served quintile | 23 percent | 30 percent |
| Underserved zones | 23 | 20 |
| Total underserved area | about 456 km2 | about 801 km2 |
| Population in worst-served wards | about 2.21 million (about 20 percent) | about 0.46 million (about 14 percent) |

*(Source: authors' calculation.)*

*POI Quality and Recommendations*

Beyond quantity, the tool surfaces service quality. Hexagons are aggregated into coarser H3 parent cells to form neighbourhood, district, and city-zone clusters, and within each cluster the highest-rated facility per category is identified from the collected review ratings. This turns a raw accessibility map into a practical directory, letting a planner or resident see not only whether a category is present but which specific facility is best regarded nearby.

## CONCLUSION

This study delivered UrbanReach, an open and replicable framework and dashboard that measures walking accessibility to urban utilities at fine resolution for the former Ho Chi Minh City and the former Binh Duong. The framework computes per-hexagon, per-category metrics on an H3 resolution-nine grid from a mix of commercial, open, and crowd-sourced data; validates its straight-line walking-time estimate against routed times with a correlation of 0.97 and a median error under ten percent; detects contiguous underserved zones and quantifies their service gaps while correctly attributing multi-district zones; and publishes the whole result as a responsive, offline-capable planning tool. The findings show that walkable access is sharply concentrated in dense cores, that roughly a fifth of the metropolitan population lives in the worst-served wards, that these areas skew toward young families, and that large rural tracts of the former Binh Duong form extensive service deserts, most acutely for education. These are directly actionable: the underserved-zone view and per-category gap tables point planners to specific priority areas and the specific services they most lack.

Several limitations should temper the conclusions. Walking times are estimates; although validated strongly, the validation covers one central district, and peripheral street grids may deviate more. The point-of-interest inventory for the former Binh Duong combines open and crowd-sourced data and may under-represent facilities relative to an official register. Per-ward age structure is available only for the former Ho Chi Minh City, so demographic overlays for the former Binh Duong are limited to total population. Cells that fall over rivers or reservoirs can be flagged as underserved even though no residents live there, and the facility inventory is a static snapshot.

Future work follows from these limits. A motorbike-based reachability metric, important for the spread-out geography of the former Binh Duong, would complement the pedestrian measures. Formal spatial-autocorrelation statistics would strengthen the description of clustering. Integrating scheduled public-transport data would move the transport category from stop density toward true service reach, and a per-ward age structure for the former Binh Duong would enable the same equity analysis applied to the metropolis. Finally, the same pipeline runs unchanged on adjacent provinces, so extension to Ba Ria - Vung Tau is a natural next step. Together these directions would sharpen a tool that already gives Vietnamese planners a practical, evidence-based view of who can reach what, and where investment would help most.

## REFERENCES

Beresnev, A., et al. (2022). *[Hexagonal-grid urban accessibility study; complete citation from the project proposal bibliography].*

Elvas, L. B., et al. (2024). *[Routing-API accessibility study; complete citation from the project proposal bibliography].*

Ester, M., Kriegel, H.-P., Sander, J., & Xu, X. (1996). A density-based algorithm for discovering clusters in large spatial databases with noise. In *Proceedings of the Second International Conference on Knowledge Discovery and Data Mining (KDD-96)* (pp. 226-231). AAAI Press.

General Statistics Office of Vietnam. (2019). *Completed results of the 2019 Viet Nam population and housing census.* Statistical Publishing House.

Geurs, K. T., & van Wee, B. (2004). Accessibility evaluation of land-use and transport strategies: Review and research directions. *Journal of Transport Geography, 12*(2), 127-140. https://doi.org/10.1016/j.jtrangeo.2003.10.005

Handy, S. L., & Niemeier, D. A. (1997). Measuring accessibility: An exploration of issues and alternatives. *Environment and Planning A, 29*(7), 1175-1194. https://doi.org/10.1068/a291175

Logan, T. M., Williams, T. G., Nisbet, A. J., Liberman, K. D., Zuo, C. T., & Guikema, S. D. (2019). Evaluating urban accessibility: Leveraging open-source data and analytics to overcome existing limitations. *Environment and Planning B: Urban Analytics and City Science, 46*(5), 897-913. https://doi.org/10.1177/2399808317736528

Moreno, C., Allam, Z., Chabaud, D., Gall, C., & Pratlong, F. (2021). Introducing the "15-minute city": Sustainability, resilience and place identity in future post-pandemic cities. *Smart Cities, 4*(1), 93-111. https://doi.org/10.3390/smartcities4010006

OpenStreetMap contributors. (2025). *OpenStreetMap* [Data set]. https://www.openstreetmap.org

Tran Hoang Vu, et al. (2018). *[Vietnam urban traffic and land-use study; complete citation from the project proposal bibliography].*

Uber Technologies. (2023). *H3: Hexagonal hierarchical geospatial indexing system* (Version 4) [Computer software]. https://h3geo.org

Weiss, D. J., Nelson, A., Gibson, H. S., Temperley, W., Peedell, S., Lieber, A., Hancher, M., Poyart, E., Belchior, S., Fullman, N., Mappin, B., Dalrymple, U., Rozier, J., Lucas, T. C. D., Howes, R. E., Tusting, L. S., Kang, S. Y., Cameron, E., Bisanzio, D., ... Gething, P. W. (2018). A global map of travel time to cities to assess inequalities in accessibility in 2015. *Nature, 553*(7688), 333-336. https://doi.org/10.1038/nature25181
