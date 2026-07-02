# Research Proposal (A2) — plain-text extraction

> Auto-extracted from `docs/A2.docx` (formatting/figures dropped). Canonical source is the .docx.

PROJECT PROPOSAL

PART I. GENERAL INFORMATION

1.1 Research project title:

UrbanReach: Data-Driven Urban Accessibility in Ho Chi Minh

The research team conducted a study to evaluate residents’ accessibility to urban utilities in Ho Chi Minh City by calculating and visualizing spatial accessibility metrics. Specifically, the team collected Points of Interest (POIs) across categories such as healthcare, education, finance, and recreation. A hexagonal grid (H3) was applied to divide the urban space into analysis units. Using the Vietmap API, the team computed travel time to the nearest POI, the number of POIs within a 2-kilometer radius, and the number of POIs reachable within a 15-minute walk from each hexagon. The results were visualized on an interactive web map using Folium and published as a Streamlit application. This study provides a clear, data-driven view of service coverage in urban areas, helping to identify under-served regions. When combined with demographic attributes (if available), the findings can support more effective urban policy planning. Through this project, the team gained valuable experience in applying spatial analytics, integrating mapping APIs, and developing decision-support tools for smart city initiatives.

PART II: RESEARCH DESCRIPTION

2.1 Overview of the research situation, both domestically and internationally

(Based on the assessment of the research situation domestically and internationally, analyze the ongoing research processes, the latest results related to the topic, evaluate the differences between the current state of science and technology domestically and globally, the issues that have been resolved, and clearly state the existing issues.)

Recent years have seen increasing attention globally to spatial inequality and accessibility to public services in urban planning. International studies have employed geographic information systems (GIS), open-source map APIs, and data-driven approaches to assess walkability, proximity to essential services, and urban infrastructure gaps. Projects in cities like New York, London, and Singapore have used hexagonal grid systems and accessibility indices to support equitable service distribution (Beresnev et al., 2022).

Domestically, research on accessibility to urban utilities remains limited and fragmented. Most existing studies in Vietnam focus on traffic flow or land use planning without integrating POI-based accessibility metrics (Tran Hoang Vu et al., 2018). Few efforts have applied fine-grained spatial partitioning (e.g., H3 hexagons) or utilized real-time mapping APIs for travel-time analysis (Elvas et al., 2024). Furthermore, the integration of demographic data to identify affected communities has yet to be widely adopted.

While international tools and models are available, they often rely on high-resolution, proprietary datasets or assume infrastructure quality not yet available in many Vietnamese cities. This creates a gap in localized, scalable, and open approaches to evaluating accessibility in smart city development. The current project addresses this by offering a practical, replicable framework tailored to the context of Ho Chi Minh.

2.2 Scientific ideas, relevance, and innovation

Limitations in Current Science and Technology:

Most current models for evaluating accessibility in urban areas are either not publicly accessible or require high-cost data sources. They often lack adaptability to cities with rapidly changing infrastructure and incomplete public data, such as those in Vietnam. Additionally, few domestic studies use dynamic APIs (e.g., Vietmap, Google Maps) to calculate real travel times or walking distances in accessibility studies.

Proposed Scientific Solution:

This project proposes a modular, data-driven framework that combines geolocation scraping, hexagonal spatial mapping, API-based travel time estimation, and interactive visualization. The proposed solution is lightweight, replicable, and optimized for Vietnamese urban contexts, particularly in Bình Dương Smart City.

2.5 Research objectives and content

2.5.1 Objectives

The project aims to develop a scientific and practical framework for evaluating the accessibility of urban utilities using spatial data analytics and interactive visualization. It responds to the growing need for data-driven planning tools in the context of smart city development.

Scientific Objective:

To build a replicable methodology for calculating accessibility metrics (e.g., travel time, POI density) using geospatial techniques, hexagonal grid systems (H3), and routing APIs. The framework will contribute to the body of knowledge on urban service accessibility and geospatial analysis in developing urban environments.

Practical Objective:

To design and deploy a web-based visualization tool that helps identify under-served areas in Bình Dương based on access to essential services (e.g., healthcare, education, financial and recreational facilities). This tool will support urban planners, policymakers, and smart city developers in making informed decisions.

The project is expected to deliver a functional prototype and methodological documentation that can be reused or scaled for other cities in Vietnam.

2.5.2 Research Content and Methods

a) Content 1: Data Collection and Processing

- Task 1: Collect POI (Point of Interest) Data and Spatial Data

Description:

Scrape or acquire geolocation data for essential public services (e.g., schools, hospitals, financial services, recreation) using APIs such as Outscraper, Google Maps, or Vietmap. Generate an H3 hexagonal grid to divide Bình Dương into micro spatial units for analysis.

Methods:

Use Python-based web scraping tools and APIs. Data will be cleaned, categorized, and structured into a geospatial dataset. The study area will be mapped using H3 hexagons for consistent spatial analysis.

Expected Scientific Outcomes and Evaluation Criteria:

A geospatial dataset of ≥5,000 verified POIs across utility categories.

High-quality POI dataset with >90% coverage and <5% missing or inaccurate coordinates.

- Task 2: Calculate Accessibility Metrics Using Map APIs

Description:

Use routing APIs to calculate key accessibility indicators for each hexagon, including:

(1) travel time to the nearest POI,

(2) number of POIs within a 15-minute walk,

(3) number of POIs within a 2 km radius.

Methods:

API calls to Vietmap or Google Maps for routing; batch processing of grid-to-POI distance and time calculations. Results stored in structured format.

Expected Scientific Outcomes and Evaluation Criteria:

Accessibility metrics generated for ≥95% of hexagons.

Metrics verified by random spot checks for consistency with actual travel patterns.

b) Content 2: Data Visualization and Dashboard Development

- Task 1: Build Interactive Visualization Dashboard

Description:

Develop a web-based dashboard to visualize accessibility scores and disparities. Users can filter by utility type, time range, or geographic region.

Methods:

Use Python (Folium, Streamlit) or equivalent tools to visualize metrics. Enable interaction with layered maps showing walkability and POI density.

Expected Scientific Outcomes and Evaluation Criteria:

Functional dashboard with accessibility overlays and filters.

Response time under 2 seconds for common interactions.

Successfully deployed as a local or cloud-hosted app.

- Task 2: Overlay Demographic Data

Description:

Incorporate demographic layers (e.g., population density, income, age) to contextualize service gaps and equity issues.

Methods:

Use public or administrative datasets (if accessible) to join with spatial grid; visualize results by demographic segments.

Expected Scientific Outcomes and Evaluation Criteria:

Merged dataset linking POI access to at least one demographic factor.

Visual identification of underserved population clusters.

c) Content 3: Evaluation, Reporting, and Dissemination

- Task 1: Analyze Spatial Patterns and Identify Gaps

Description:

Interpret the accessibility data to identify spatial disparities and areas of low service coverage. Propose potential planning or policy implications.

Methods:

Descriptive statistics, spatial clustering, and visual pattern recognition. Use map overlays to highlight priority zones for service improvement.

Expected Scientific Outcomes and Evaluation Criteria:

Identification of at least 3 underserved zones with supporting evidence.

Summary report with visual and statistical justification.

- Task 2 & 3: Writing and Submitting Research Publications

Description:

Prepare a full research report and one academic paper summarizing methods, findings, and implications.

Methods:

Follow standard scientific writing structure. One paper will be submitted to EIUSC 2026.

2.7 Research Contributions

2.7.1 New contributions to knowledge; the extent to which the research problem is addressed

This study advances the field of urban data analytics by proposing a practical framework for evaluating accessibility to public services using geospatial techniques and hexagonal spatial partitioning. The project integrates accessibility metrics—such as walk time, POI density, and proximity-based reach—with real-world map APIs to provide fine-grained spatial insights. It also explores the use of visualization tools and open-source libraries to model service coverage at scale. This contributes a replicable method to urban analytics research and helps fill the gap in localized, data-driven accessibility analysis—particularly in the context of emerging smart cities like Ho Chi Minh.

2.7.2 Practical contributions and the potential for real-world application

The research results in a functional and interactive web application that visualizes urban accessibility metrics across thousands of micro-areas. This tool can directly support urban planners, local governments, and developers in identifying under-served zones and making evidence-based decisions. It also has high potential for extension to other cities or service domains (e.g., healthcare, education, or public transport). The methodology and tools developed can be reused for planning, investment, and smart city management, contributing to Bình Dương’s digital transformation roadmap.

2.7.3 Development of the research group

(Comparison of the group's expertise with domestic and international groups in the same field)

The research group consists of young, multidisciplinary members with backgrounds in information systems, networks, and applied data science. While the group is relatively early in its publishing journey, its ability to develop and implement solutions comparable to international practices (e.g., H3 grid systems, map APIs, and Streamlit dashboards) demonstrates strong potential. Compared to other domestic research teams, this group is one of the few applying geospatial analysis tools to smart city contexts. With continued institutional support and collaboration, the team is well-positioned to expand its impact both nationally and regionally.

PART III: APPENDIXEXPLANATION OF EXPENSE ITEMS

Unit: VND

No.

ITEM DESCRIPTION

Unit

Quantity

Unit Price

Amount

Funding Source

Notes

EIU

Other (.......)

I

Materials, Supplies, and Consumables

1

2

3

II

Field Investigation and Data Collection (e.g., number of forms, expenditure/form)

Form

III

Participation in Scientific Conferences

1

International conferences held abroad

-

Southeast Asian countries

Time(s)

-

Other countries

Time(s)

2

International conferences held domestically

Time(s)

3

Domestic scientific conferences

Time(s)

IV

Publication in Scientific Journals Listed by NAFOSTED

1

International publications

paper

2

Domestic publications

paper

V

Inventions, Patents, and Scientific Products Registered for Intellectual Property Rights

1

Domestic intellectual property registration

-

Patent

certificate

-

Other IP rights (utility solutions, industrial designs, trademarks, etc.)

certificate

2

Overseas intellectual property registration

certificate

VI

Services Supporting Research Activities

1

….....................

Total Budget
