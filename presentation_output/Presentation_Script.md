# UrbanReach: Data-Driven Urban Accessibility in Ho Chi Minh City

EIUSC International Conference 2026 · Do Dang Thanh Huy, Nguyen Ngoc Thanh and Dang Thai Doan

**Estimated delivery: 12:00, including two screenshot-led demonstration steps.** Allow a brief pause to read the map, validation scatterplot and zone table.

## 1. UrbanReach

**0:00–0:35 · 0:35**

Which schools, clinics and markets are within fifteen minutes of home? That’s the idea behind the fifteen-minute city. In UrbanReach, we take each neighbourhood in turn and estimate which everyday services are within a fifteen-minute walk. Today I’ll show you how that picture changes across former Ho Chi Minh City and Bình Dương, and how a map of individual neighbourhoods revealed one education gap spanning six former districts.

*Accepted paper, Accessibility Metrics and Introduction*

## 2. How can planners locate service gaps after a boundary change?

**0:35–1:30 · 0:55**

The bright centre of this map shows where services cluster in former Ho Chi Minh City. If we averaged access across the whole city, that concentration would be hard to see. Even a ward average can hide differences between neighbourhoods. The 2025 merger gave planners responsibility for a larger territory, while historical census figures still refer to earlier wards. We wanted to compare seven everyday needs on a common grid and keep the link to population data. That lets planners ask both where services are scarce and who lives in the affected wards.

*Accepted paper, Introduction, Accessibility Metrics and Fig. 7*

## 3. One grid covers two very different inventories

**1:30–2:30 · 1:00**

We divided each region into H3 resolution-nine hexagons. Each cell covers about twelve hundredths of a square kilometre, small enough to see differences within a ward. The grid stays fixed when administrative boundaries change. For former Ho Chi Minh City, the study used a commercial inventory. In Bình Dương, the team combined OpenStreetMap with searches targeted by ward and service category. OpenStreetMap supplied roughly three fifths of the final inventory, but only about one sixth of its healthcare records. Adding a second source therefore mattered differently across categories. Historical OpenStreetMap polygons linked old and new wards. For former Ho Chi Minh City, the team allocated updated totals among old wards in proportion to their 2019 populations.

*Accepted paper, Study Area, Data Sources and Table 1*

## 4. A 15-minute walk covers a smaller area than the 2 km inventory

**2:30–3:35 · 1:05**

Take a school one and a half kilometres from a cell centre. Do we count it? For neighbourhood supply, yes. It sits inside the two-kilometre search radius used for the Weighted Accessibility Index. That radius also contains every destination in our longest time budget, thirty minutes. For the fifteen-minute question, we estimate the time on foot. We multiply straight-line distance by 1.35 for street detours and assume five kilometres per hour. That puts the fifteen-minute cutoff at 926 metres, so this particular school falls outside it. The distinction matters to a family: a school can contribute to the area’s supply and still be too far away for a child to reach within that budget.

*Accepted paper, Accessibility Metrics, Eqs. 1–2*

## 5. From individual cells to cross-district zones

**3:35–4:40 · 1:05**

A planner needs to know whether several low-scoring cells form one continuous area. For a chosen service count, we flag cells at or below the twentieth percentile. Ties matter here. If many cells have zero schools, far more than a fifth can qualify. DBSCAN then connects flagged cell centres within 450 metres, using great-circle distance. Neighbouring centres are about 374 metres apart. Setting the minimum point count to one lets adjacency define the groups, and we apply the minimum zone size afterwards. Each group has an area, a district breakdown, and category gaps relative to the regional mean. In the implementation, Python prepares regional data files ahead of time. Streamlit reads those files and caches the geometry, while Folium draws the map when a user changes the view.

*Accepted paper, Underserved Zone Detection and Dashboard Implementation*

## 6. How close are the estimates to routed walks?

**4:40–5:50 · 1:10**

How much confidence should we place in that estimate? In District 3, a central district of Ho Chi Minh City, we compared 2,000 cell-to-destination pairs with pedestrian routes from VietMap. Each dot is one comparison. On the dashed line, the two times agree. The correlation was 0.970. In more familiar units, the median absolute difference was 72 seconds, and the median absolute percentage error was 9.4 percent. That gives us a check on the travel-time calculation in this district. Whether someone would actually make the trip is a separate question. Heat, monsoon rain and an unshaded street can make even a short trip unattractive. Peripheral road networks also need their own routing checks.

*Accepted paper, Fig. 6, Table 2 and Conclusion*

## 7. A 15-minute walk reaches nearly six times as many services in former HCMC

**5:50–6:55 · 1:05**

At fifteen minutes, the average cell has twenty recorded destinations within reach in former Ho Chi Minh City and three and a half in former Bình Dương. Now look at the cells with none at all: 41 percent and 61 percent, respectively. These are shares of land cells. Estimating how many residents face that gap requires population data. We also asked what happens if five kilometres per hour is too fast. At slower speeds, down to three and a half kilometres per hour, fewer destinations came within reach. In both regions, every cell originally in the worst-served fifth remained there. The assumed pace changes how large the shortfall looks, but the same places still warrant attention.

*Accepted paper, Reachability by Walking Time Threshold and Conclusion*

## 8. The largest education gap spans six former districts

**6:55–7:55 · 1:00**

The red area is the largest connected education zone in the accepted paper. It contains 10,867 cells and covers about 1,304 square kilometres in the north of former Bình Dương. That is nearly half the region’s gridded land area. The smaller coloured patches are separate zones. A single district name would make the red area look like one district’s problem, even though it crosses six former districts. This result comes from the education count within two kilometres. It answers where low education supply is spatially continuous. A different question is how many cells have no school inside a fifteen-minute walk. I’ll use the next two screens to show how a planner can switch between those questions.

*Accepted paper, Fig. 9 and Accessibility in Binh Duong*

## 9. Explore walking access to schools

**7:55–8:55 · 1:00**

Suppose a planner asks where a family would need to look beyond the immediate neighbourhood for a school. In Map Explorer, choose former Ho Chi Minh City, select Education, and set the walking-time budget to fifteen minutes. Each cell now shows the number of recorded education facilities available within that estimated time from its centre. Look at the darker cluster, then at the regional summary. The median cell reaches zero. Moving the slider lets us ask how much additional travel time would bring more options within reach. To find places where several neighbouring cells share a shortage, we can switch to the zone view.

*Running application · Map Explorer, interpreted using the accepted paper’s Accessibility Metrics*

## 10. Trace the education gap across district lines

**8:55–9:50 · 0:55**

In Underserved Zones, switch to former Bình Dương and choose the education count within two kilometres. Set the threshold to twenty percent and the minimum zone size to two cells, as specified in the paper. The current interface opens with a three-cell minimum, so this step matters. Read the totals first. There are thirteen zones, covering 11,242 cells. Then read the first row. Its 10,867 cells account for most of the total. The district columns and downloadable table identify which jurisdictions share that zone. The outline and the table are visible even though the online background tiles request an API key. The preceding paper map shows the full footprint.

*Running application  ·  Underserved Zone Analysis*

## 11. School and transit gaps overlap in Bình Dương

**9:50–11:05 · 1:15**

Start with the 17,650 cells in former Bình Dương that have no recorded school or kindergarten within an estimated fifteen-minute walk. Within that group, 91.6 percent also lack a recorded transit stop within two kilometres. That overlap gives education and transport planners a place to start a joint investigation. The next decision depends on local conditions. Where families live far from existing schools, planners can investigate sites for new places. Where a school has spare places farther away, a feeder route might connect families to it. A stop on a map tells us where to check the timetable. School capacity, the number of children nearby and whether a service runs at school hours all matter before choosing an intervention.

*Accepted paper, Policy Implications and Conclusion*

## 12. Where should planners look next?

**11:05–12:00 · 0:55**

We began by asking which everyday services are within fifteen minutes of home. The dashboard lets a planner start with that question in one neighbourhood, then look across the map to see whether nearby communities share the same gap. In northern Bình Dương, the largest area with few schools extends across six former districts. A useful next step is to bring those districts together to check where children live, which schools have places, and whether bus timetables fit the school day. That would help planners decide where a new school or a better connection would make the greatest difference. Thank you.

*Accepted paper, Accessibility Metrics, Policy Implications and Conclusion*

## Presenter-only Q&A · after the timed talk

**Why use a fifteen-minute walk in Vietnam when motorbikes are so common?**

Motorbikes are common here. We wanted to measure what a resident can still reach when a motorbike is unavailable. Think of a family with one motorbike: if a parent takes it to work, which schools or clinics can the rest of the family reach on their own? A map based on riding time would give them access to a vehicle they may only have some of the day. The fifteen-minute benchmark lets us see where those residents have few nearby options. Finding out how people actually travel would require trip data.

*Source: Authors’ response to reviewer 1.1 and accepted paper, Accessibility Metrics.*

## Presenter reference

The framing of the fifteen-minute city follows the authors’ response to reviewer 1.1 in docs/Paper/RESPONSE TO REVIEWER - v2.docx and the accepted paper’s Accessibility Metrics section. Scientific results are from the accepted paper, docs/Paper/EIUSC_2026_PDF_43.pdf. Figures on slides 2, 6 and 8 are taken from that PDF. The regional reachability chart uses the published means. Slide 11 uses separate denominators for the two percentages.

Slides 9 and 10 show fresh local browser captures of Map Explorer and Underserved Zones. The live app defaults to three cells per zone. Set the minimum to two to match the paper. In this run, cached background tiles rendered for former Ho Chi Minh City. The online Bình Dương basemap returned an API-key notice, visible behind the rendered zone polygons. Use the paper map on slide 8 for the full geography.

Additional views opened during verification included Ward Analysis (rankings and demographic scatterplot), Data Report (education category filter and ward table), Recommendations (rated POIs grouped by H3 parent cell), and Summary Report (regional narrative and Markdown download control).
