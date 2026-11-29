# Dissertation Shared Memory: India AI Data Centres

Read the PROTOCOL and CORE sections at the start of every task, then only the last 10 LOG entries. CORE is edited only by the user. Chats only append to the LOG at the very bottom.

# PROTOCOL

START of every task: read this doc. Say in 2 lines what you understood and what the LOG shows is already done. Do not redo logged work. Do not contradict CORE silently.

END of every task: append ONE entry at the very end of the doc, using insertText with endOfSegmentLocation (no index needed) and requiredRevisionId from a fresh read\_doc. If the write is rejected, read again and retry. Never edit or delete earlier entries or CORE.

Entry format (max 150 words):

\[YYYY-MM-DD \| Chat X \| Workstream \#\] Done: ... \| Files created/changed: ... \| Numbers changed (old \-\> new, tag \[S\] or \[I\]): ... \| Decisions and why: ... \| Conflicts touched (CORE conflict \#): ... \| Open issues / next step: ...

Entry rules: tag every number or claim \[S\] sourced or \[I\] inferred. No invented numbers, URLs or citations. If your result contradicts CORE, flag it under Conflicts or Open issues and never present it as settled. No passwords, tokens or personal data.

# CORE 1\. Project

Title: Assessing the Environmental and Grid Sustainability of India's AI Data Center Expansion: A Policy and Quantitative Energy Modeling Analysis. Researcher: Chetan (M2023BSASS013), B.S. Analytics and Sustainability Studies, TISS. Non-technical background; comfortable with complex models if explained plainly.

Core question: can India's grid, RE trajectory and stressed water resources sustainably support hyper-concentrated AI/hyperscale data centre growth?

# CORE 2\. Objectives

1\. Ground-truthed inventory of 118 sites, 14 states, 29 districts, operational vs planned, IT load and facility load kept separate. 2\. Geospatial risk matrix: DC demand x CGWB 2025 aquifer stress x Jal Jeevan Mission tap equity x CEA state peak load x PFC 14th DISCOM rating. 3\. Bibliometric (Lens.org) and empirical literature synthesis (water, energy/grid), India vs international precedents. 4\. Policy analysis: state subsidies vs local carrying capacity; no DC-specific EIA mandate. 5\. Public GIS dashboard (GitHub Pages) for transparent, reproducible evidence.

# CORE 3\. Workstream status

1 Inventory: DONE v1.2 (data\_centres\_final\_v1\_2.json/.csv, 251-URL registry). 2 Coordinates: 90/118 verified; the other 26 are confirmed unlocatable and further passes are barred. 3 Groundwater: CGWB 2025 for 29 districts, 8 over-exploited; JJM tap data as of 28 Oct 2026; Bengaluru Urban is the water-equity frontline (177.3% extraction, 72.6% rural tap coverage). 4 Grid/DISCOM: CEA peak loads, Rajya Sabha Q153 supply hours, 23 DISCOMs graded (PFC 14th); stress sits at EHV substations, not state generation balance. 5 Risk matrix and master Google Sheet (12 tabs, 189-variable dictionary): W\_baseline 1-4 (Safe=1 to Over-Exploited=4); E\_combined \= E\_baseline x (1 \+ DC Planned MW / State Peak MW); Overall \= equal-weighted water \+ energy; live sheet sets W\_combined \= W\_baseline (conflict 12). 6 Literature: Lens.org gap analysis (core India AI-DC-grid-water intersection under 0.35% of corpus), water workbook (14 sources, 215 rows), energy workbook (13+ sources, 16 sheets). 7 Policy: 11 state policies mapped; sustainability is never the primary siting driver (drivers: subsea cable and latency, anchor tenant, captive land/power/water, state concessions, talent); EIA 2006 treats DCs as Category B/B2 building or township projects and ignores operational power and cooling water. 8 Dashboard: built (vanilla JS, Leaflet) and deployed on GitHub Pages; spec in agent.md. 9 Methodology: 11-section Google Doc (id NqTGBvQG7jnGHM2nJijkAp).

# CORE 4\. Rules for all chats

Process: one step at a time; confirm before any major build. Plain-language reasoning. Concise. Copyable formats (TSV, JSON, Markdown, XLSX). Budget and compute conscious. Do not redo finished or barred work (see CORE 7).

Evidence: tags \[S\] sourced data, \[I\] researcher inference; never present \[I\] as \[S\]. Tiers: \[P\] primary (filings, exchange disclosures, G.O.s, parliamentary replies, gazettes, tariff orders); \[S\] secondary (tier-1 press, trade press, ICRA/CRISIL, IEA/WRI/CEEW); \[T\] trackers, blogs, Wikipedia, Scribd \= discovery leads only, never sole support.

No fabricated data, URLs, parliamentary citations, quotes or '100% verified' badges; if unsure, say so. URLs only if validated with live tools; no bare corporate homepages as evidence. Dates only if visible in the source. Quotes max 25 words. No benchmark-fitting: report variances honestly.

Data integrity: NEVER add IT load MW and facility load MW together. Nested sub-phase rows are excluded from totals (sum\_ok \= true). Spatial precision order: Exact site \~100 m \> Plot/Industrial village \~1 km \> Locality/SEZ \~5 km \> City centroid \> District centroid \> Unknown; no blind automated geocoding. Groundwater units ham (1 ham \= 10,000 m3). CGWB bands: Safe under 70%, Semi-Critical 70-90%, Critical 90-100%, Over-Exploited over 100%.

Ethics: public records only; respect site terms when scraping; disclose uncertainty; flag hyperscaler greenwashing and corporate-sourced claims; treat water equity and community land conflicts as first-class findings.

# CORE 5\. Dataset constants

118 records \= 114 campuses \+ 4 nested sub-phases; 14 states; 29 hosting districts; 2 district-less rows (CORE16, CORE119). Operational: IT 1,380.54 MW; Facility 37.00 MW. Planned: IT 9,362.90 MW; Facility 9,141.00 MW; total pipeline 18,503.90 MW (about 13x operational IT). Verification: 28 sites with 2+ independent sources; 40 \[P\]; 49 \[S\]; 1 unverified; scope is 5 MW or more, or AI-ready. Coordinates: 90 of 118 (76.3%) verified; 26 sites have no public spatial footprint.

Over-exploited hosting districts (CGWB 2025): Gurugram 194.60%, Bengaluru Urban 177.30%, Bengaluru Rural 146.80%, Chennai 121.72%, Indore 118.00%, Gandhinagar 111.30%, Sonipat 108.70%, Gautam Buddha Nagar 105.20%.

C\&W H1 2026 benchmark (MW): Mumbai 890, Chennai 214, Delhi NCR 183, Bengaluru 162, Hyderabad 151, Pune 133, Kolkata 22 (stated total 1,789; components sum 1,755). Dataset variance: Mumbai \-295, Chennai \+51, Hyderabad \-80, Bengaluru \-67, Pune \+24, Kolkata \+16.

CEA CO2 Baseline V22.0 (Aug 2026): all-India grid EF 0.6780 tCO2/MWh excl. imports (Results\!O14); BM 0.4459; CM 0.7077. Single national factor; no regional factors exist.

# CORE 6\. Open conflicts (OPEN unless marked)

1 Planned IT 9,362.90 MW / 29 groups vs earlier 9,332.90 MW / 31 groups \[use 9,362.90 unless reconciled\]. 2 Adani Odisha 1 GW: Khordha vs Cuttack/Naraj. 3 AP water tariff subsidy: Reliance 15%/10 yrs vs Google-Raiden 25%/10 yrs. 4 Sify capex: Rs 15,266 cr vs Rs 16,466 cr. 5 CtrlS: rows sum 162.4 MW vs ICRA Oct 2026 150 MW vs CEO claim 370 MW. 6 NTT NAV2: 50 MW (promo) vs 43 MW (ICRA Aug 2025). 7 L\&T Kanchipuram: 30 MW vs 12 MW. 8 Gujarat installed capacity: 69 GW vs about 74 GW. 9 UP DC policy target: 20 GW (summary) vs 2 GW \+ Rs 2 lakh cr (G.O. 536/78-2-2026/E-105226) \[G.O. prevails\]. 10 Maharashtra green DC RE mandate: 100% (Oct 2024\) amended to 51% (Jun 2026), eligible parks 3 to 20\. 11 AP RE share: none codified vs 70% announced 25 Sep 2026 (no G.O. yet). 12 Risk model: W\_combined omits DC water demand in the live sheet, but the methodology doc says to add it. 13 DC demand pressure formula combines planned IT \+ facility MW (violates the no-combining rule). 14 CEA EF: 0.6751 (incl. imports) vs 0.6780 (excl.) \[use 0.6780\]. 15 Parliament projections: 13.56 GW (general DCs, 13 Mar 2026), 26.3 GW additional (AI DCs, 27 Jul 2026), about 17 GW (CEA, 7 Aug 2026); different scopes, not a 'doubling', do not split 17.0 \+ 9.3.

# CORE 7\. Superseded / ignore list (do NOT reuse)

Files: facilities.csv (37 rows); facilities\_merged\_v2.json (89 rows); district\_inputs\_combined v1/v2; state\_energy\_inputs v1/v2; coordinates\_so\_far\_v1; coordinates\_maharashtra\_batch1; raw grid\_A/B/C batches; dissertation\_context\_brief v1 and v2. Lens.org counts A=33, B=50,000, C=109, E=202, F=141 (defective queries).

Fabricated citations: Unstarred Q 956/2468, invented MP names, Rajya Sabha sessions 263/264, 'Midterm Review of the 20th EPS'. Claims: demand 'nearly doubled' Mar-Jul 2026; 17.0 \+ 9.3 \= 26.3 GW split; '20.5 GW' / '19 GW' pipeline headlines; UP 20,000 MW; AP legally codified 70% RE; Ashburn '50 million sq ft idle without power' (disproved, vacancy 0.2%). Emission factors 0.7117 (V21.0) and 0.6751 (incl. imports); use 0.6780.

Rejected coordinates: CORE20, CORE34, CORE57, CORE35, CORE77, CORE72, CORE71; all legacy Nominatim output. Discredited entries: 'STT 600 MW' (was CtrlS); AIRAWAT (C-DAC supercomputer, not commercial); AWS/Google speculative per-site MW; Kolkata '22.4 MW before CtrlS' hack. Abandoned: framing Options A-D; risk design adding DC water demand to CGWB bands; further research rounds on the 26 unlocatable sites.

# LOG (append-only; newest entry at the very bottom)

\[2026-11-26 \| Setup chat \| Shared memory\] Done: created this doc with PROTOCOL, CORE 1-7 and LOG from final\_merged\_context.md. \| Files created/changed: this Google Doc only. \| Numbers changed: none (copied from brief) \[S\]. \| Decisions and why: Google Doc chosen because GitHub connector is read-only (403 on writes); chats append here with endOfSegmentLocation. \| Conflicts touched: none. \| Open issues / next step: each chat runs the onboarding prompt and appends a catch-up entry.

\[2026-11-26 \| Chat: Methodology, Literature, Ethics \| Workstreams 9, 6, ethics\] Done: drafted methodology, literature review (from both source registers and cross-cutting parts 1-2; extraction files unread) and ethics assignment as Claude Docs. \| Files created/changed: three Claude Docs (artifact ids 5uGNV8MEokvX6JpD5M1meH, W5yj8SqS3U7dQqXmGJV6Ny, LPyyoFe6pTD3Mcb2K49J4c); methodology differs from the Google Doc in CORE 3\. \| Numbers changed: none \[S\]. \| Decisions and why: left out CEEW 150 bn L and P13 Bengaluru draft pending checks \[I\]. \| Conflicts touched: none of CORE 6; workbook E11\_P cites Q956 and 20th EPS (CORE 7\) \[S\]. \| Open issues / next step: check PDFs: P13 137 vs 13,700 ham; CEEW 150 bn L 2024 vs 2030; EXT-192/190 locators; Patterns article 100278 vs 101430; E01 authors; CEEW funding.

\[2026-11-27 \| Chat: Energy and water \| Workstreams 3, 4, 5\] Done: scored 34 states/UTs \[S\] (energy supply, delivery; groundwater) and 29 hosting districts; built two matrices. \| Files created/changed: energy\_scores\_all\_states\_v2.csv; water\_scores\_all\_states\_v2.csv; water\_district\_benchmark\_v1.csv; district\_energy\_matching\_v3.csv; energy\_water\_state\_matrix\_v1.csv; energy\_water\_district\_matrix\_v1.csv. \| Numbers changed: over-exploited hosting districts 8/29 (27.59%) vs 86/680 others (12.65%), Fisher p 0.043, CI 0.97-6.41 \[I\]; CGWB printed stages used, e.g. Bengaluru Urban 177.28 vs 177.30 \[S\]; 6 districts high on 2 of 3 dimensions \[I\]. \| Decisions and why: no composite score or weights (no literature); Safe means 70% or below, as CGWB Sec 6.3 puts UP (70.00%) there \[S\]. \| Conflicts touched: CORE 12, 13 (IT and facility MW kept separate, no DC water demand added); CORE 4 band wording contradicted, user decides; JJM dates mixed (28 Oct district, 25 Nov state). \| Open issues / next step: 8 city peaks unsourced; siting-reason and water-source prompts not yet run.

\[2026-11-27 \| Chat: Energy and water handoff \| Workstreams 3, 4, 5, 8\] Done: added tab DATA HANDOFF (file list, columns, score rules, sources, caveats, conflicts) so other chats can use the energy, DISCOM, groundwater and matrix data, for example for a dashboard update, without rerunning. \| Files created/changed: this doc (new tab and this entry). \| Numbers changed: none \[S\]. \| Decisions and why: detail kept in a tab because log entries are capped at 150 words \[I\]. \| Conflicts touched: CORE 3 item 5, CORE 4 band wording, CORE 5 rounded stages (details in tab). \| Open issues / next step: data files live on Chetan's computer and must be uploaded to each chat; dashboard update not started.

\[2026-11-28 \| Chat: Energy and water \| Workstream 8\] Done: defined an energy toggle for the dashboard state layer, to be built by Chetan's coding agent, with 4 modes: 1 peak demand (MW); 2 demand vs firm capacity (supply score 1-5); 3 demand vs firm plus renewables at nameplate (new fields headroom\_total\_pct and supply\_score\_total\_nameplate; upper bound; changes 15 of 33 scores) \[I\]; 4 DISCOM score (PFC 14th; 11 mapped states unrated). \| Files created/changed: none yet; agent will write energy\_toggle\_report.md. \| Numbers changed: none. \| Decisions and why: no renewable credit factor (none sourced) \[I\]; substation additions in tooltip only. \| Conflicts touched: none new. \| Open issues / next step: agent output unchecked; a reviewer chat should verify the report against the test values in the prompt once Chetan uploads it.  
DATA HANDOFF v1 \| 2026-11-27 \| from chat: Energy and water  
Use this tab, not the full history, to work with the energy, DISCOM, groundwater and matrix data (for example to update the dashboard). Update it only when the data files change. Tags: \[S\] sourced, \[I\] inferred.

A. WHERE THE DATA IS  
The files sit on Chetan's computer, not in this doc. Ask Chetan to upload them. Claude checked: energy v2, water v1, district v3, water benchmark v1. Water v2 was not opened by the reviewer.  
1\. energy\_scores\_all\_states\_v2.csv (36 rows x 45 columns; one row per state/UT). Key columns: state, data\_centre\_state, peak\_demand\_MW, firm\_capacity\_MW, headroom\_pct, supply\_score, substations\_added\_total\_MVA, mva\_per\_peak\_mw, substation\_score, avg\_discom\_score, discom\_score, delivery\_score, delivery\_score\_grade\_based, delivery\_score\_variant (Delhi, Odisha), sensitivity\_max\_supply\_score (14 data-centre states only), flags.  
2\. water\_scores\_all\_states\_v2.csv (36 x 33). Key columns: state, cgwb\_stage\_of\_extraction\_pct, water\_score, water\_stress\_category, cgwb\_units\_\* (assessment units), jjm\_rural\_tap\_coverage\_pct, jjm\_quartile\_rank, jjm\_as\_of\_date, borderline\_stage\_flag.  
3\. water\_district\_benchmark\_v1.csv (29 x 10): hosting-district stage, category, national rank of 709, state median, ratio to median.  
4\. district\_energy\_matching\_v3.csv (29 x 47): district to dispatch centre and utilities, state scores, planned IT MW and facility MW (net) with % of state peak, facility counts by reporting basis, district water columns, city peak (only Delhi verified).  
5\. energy\_water\_state\_matrix\_v1.csv (36 rows) and 6\. energy\_water\_district\_matrix\_v1.csv (29 rows): scores side by side plus a count of high-risk dimensions. Best files for dashboard layers.  
State names are identical and in the same order across files 1, 2 and 5\. Districts join on district and state.

B. HOW EACH SCORE IS BUILT (1 \= low risk, 5 \= high; water 1 to 4\)  
Supply: headroom \= (firm capacity \- peak demand) / peak demand. Firm \= total installed minus wind/solar/biomass, as on 28 Feb 2026; peak \= Apr 2025 to Feb 2026 \[S: CEA Executive Summary on Power Sector, Feb 2026, pp. 21-26 and 39\]. Bands: \+10% or more \= 1; \+3 to \+10 \= 2; \-3 to \+3 \= 3; \-10 to \-3 \= 4; below \-10 \= 5 \[I: bands are our choice\].  
Substation: intra-state 220 kV and above MVA commissioned in FY2025-26 divided by peak MW \[S: CEA, Sub-Stations Completed during FY2025-26, as on 31 Mar 2026\]. Bands: 0.20 or more \= 1; 0.15 to 0.20 \= 2; 0.10 to 0.15 \= 3; 0.05 to 0.10 \= 4; below 0.05 \= 5 \[I\].  
DISCOM: mean of state-owned DISCOM scores \[S: PFC 14th Integrated Rating, FY25\]. Bands: 85 or more \= 1; 65 to 85 \= 2; 50 to 65 \= 3; 35 to 50 \= 4; below 35 \= 5 (PFC grade cut-offs). A grade-based version sits in separate columns.  
Delivery \= average of substation and DISCOM scores. Delhi and Odisha have no state-owned DISCOM: primary is NA and a private-DISCOM variant is provided.  
Water: CGWB 2025 stage of extraction \[S: National Compilation on Dynamic Ground Water Resources, Annexure I p.171, Annexure III(A) p.215\]. 70% or below \= 1; up to 90 \= 2; up to 100 \= 3; above 100 \= 4\. Tap coverage from the JJM live dashboard, 25 Nov 2026 \[S\]. Quartiles are rank-based; the 75/90 equity bands were proposed by us and are not from the brief.  
High-risk dimension rule \[I\]: supply 4-5, delivery 4-5, water 3-4 (for districts: Over-Exploited). Counts only. No composite score and no weights, because no literature supports any.

C. KEY RESULTS (for checking, not to copy blindly)  
Data-centre states, supply / delivery / water: Andhra Pradesh 1/2.5/1; Maharashtra 2/4.0/1; Tamil Nadu 2/3.0/2; Gujarat 3/1.0/1; Uttar Pradesh 3/3.5/1; Madhya Pradesh 4/3.5/1; Telangana 4/4.5/1; Karnataka 5/3.0/1; West Bengal 5/2.5/1; Bihar 4/2.5/1; Chhattisgarh 1/2.0/1; Delhi 5/3.5\*/3; Haryana 5/2.0/4; Odisha 1/2.0\*/1 (\* private-DISCOM variant) \[I\].  
State view: data-centre states are not riskier than other states (average 0.79 high-risk dimensions vs 0.79) \[I\].  
District view: 8 of 29 hosting districts are over-exploited (27.59%) vs 86 of 680 other districts (12.65%); Fisher exact p \= 0.043, exact CI 0.97 to 6.41, so borderline \[I\]. Six districts are high on 2 of 3 dimensions: Gurugram, Sonipat, Bengaluru Urban, Bengaluru Rural, Indore, Ranga Reddy \[I\].

D. CAVEATS TO CARRY INTO ANY DASHBOARD  
\- Energy scores are state-level. Mumbai Suburban and Gautam Buddha Nagar are served by A+ private utilities (AEML 99.75, NPCL 96.18), so their delivery risk is overstated.  
\- Never add planned IT MW and facility MW: each facility reports one basis only.  
\- City peak demands are unsourced except Delhi (which equals the state peak). Do not show city-peak ratios.  
\- JJM: state figures are 25 Nov 2026; older district figures are 28 Oct 2026\. Delhi and Chandigarh are not reported by the dashboard.  
\- Max-peak sensitivity (14 data-centre states only) changes: Maharashtra 2 to 3, Tamil Nadu 2 to 4, Gujarat 3 to 4, Uttar Pradesh 3 to 4, Bihar 4 to 5, Odisha 1 to 4\.  
\- DVC is a utility, not a state. Andaman and Nicobar and Lakshadweep are excluded from comparisons. Nine non-data-centre states have no delivery score.  
\- Groundwater is only one water source. Operator water use is not disclosed.

E. CONFLICTS WITH CORE (Chetan to settle)  
\- CORE 4 says Safe is under 70%. The data uses 70% or below (CGWB Sec 6.3 puts Uttar Pradesh at 70.00% in Safe). This moves Uttar Pradesh from 2 to 1\.  
\- CORE 3 item 5 (E\_combined formula, equal-weighted overall) is not used here; it also touches CORE 13 (adds IT and facility MW).  
\- CORE 5 lists district stages rounded (Bengaluru Urban 177.30); CGWB printed values are used (177.28).

F. NOT DONE YET  
Siting-reason and water-source agent prompts not run. Carbon, climate, hazards, land, air quality, community and waste factors unscored. 8 city peaks unsourced. Total 220 kV+ capacity by state not collected. Dashboard update not started (spec is in agent.md, see CORE 3 item 8).

[2026-11-29 | Chat: Energy nameplate supply scores | Workstreams 4, 8] Done: added headroom_total_pct, supply_score_total_nameplate, sensitivity_max_headroom_total_pct, sensitivity_max_supply_score_total_nameplate, and total_basis_note to create energy_scores_all_states_v3.csv (0 diffs on v2 columns) [S]; 33 states scored [S]; 15 of 33 scores differ from supply_score [I]; DVC, Andaman & Nicobar, and Lakshadweep left unscored [S]. | Files created/changed: energy_scores_all_states_v3.csv (root and DATA/ENERGY). | Numbers: 15 scores changed from firm baseline [I]; key shifts include Maharashtra 4.9% (Band 2) -> 97.9% (Band 1) [S], Rajasthan -9.8% (Band 4) -> 215.4% (Band 1) [S], West Bengal -23.5% -> -17.7% (remains Band 5) [S], Delhi -18.5% -> -12.5% (remains Band 5) [S], Bihar -6.4% (Band 4) -> 1.1% (Band 3) [S]. | Decisions: total_basis_note added clarifying upper bound nameplate without firm delivery or RE credit [I]. | Conflicts touched: none. | Open issues / next step: connect v3 data to dashboard Option 3.

[2026-11-29 | Chat: Energy v3 corrections & DC columns | Workstreams 4, 8] Correction to 2026-11-29 entry: nameplate headroom values are calculated, so tag them [I]; column name is sensitivity_max_supply_score_total_nameplate; key shifts are Maharashtra 4.9% (Band 2) -> 97.9% (Band 1) [I]; Rajasthan -9.8% (Band 4) -> 215.4% (Band 1) [I]; Bihar -6.4% (Band 4) -> 1.1% (Band 3) [I]; West Bengal -23.5% -> -17.7% and Delhi -18.5% -> -12.5% (both stay Band 5) [I]. Done: recounted dc_facility_count_it_basis (91 total) and dc_facility_count_facility_basis (27 total) from inventory to add up to dc_facility_count in every state (AP 7/8, TG 9/5) [I]; added dc_nested_subphase_count (AP=4, others=0) [S] and dc_campus_count (114 total) [I]; added dc_planned_facility_gross_mw (AP 5,372 MW) [S] and dc_planned_facility_gross_pct_of_state_peak (AP 39.8%) [I] next to net columns; logged dc_planned_it_pct_of_state_peak and dc_planned_facility_net_pct_of_state_peak [I]. IT and facility MW separated [S].


[2026-11-29 | Chat: Energy Options 3 & 5 enabled | Workstreams 4, 8] Done: enabled Option 3 (nameplate capacity headroom incl. renewables, Band 1 lightest amber to Band 5 darkest brown, 0 diffs vs v3 CSV) and added Option 5 (planned DC load as % of peak, sub-toggles for IT-load and net facility-load bases, purple sequential ramp) [I]. 'No records on this basis' hatched pattern displays only when basis count is 0 [I]; Odisha IT basis (count 1, 0 MW) uses lowest class with hover line 'records on this basis report 0 planned MW' [S]. Percentages below 1% show two decimals [I]. Reconciled 118 facilities across 14 DC states (91 IT + 27 facility); AP shows 4,872 MW net (36.1%) and 5,372 MW gross (39.8%) [S]. IT and facility MW never summed [S]. Subnav supports mobile horizontal scrolling [I]. All six acceptance checks PASS [S].

[2026-11-29 | Chat: DC load percentages 3-decimal precision | Workstreams 4, 8] Done: recomputed dc_planned_it_pct_of_state_peak, dc_planned_facility_net_pct_of_state_peak, and dc_planned_facility_gross_pct_of_state_peak to 3 decimal places across all 14 DC states [I]; regenerated energy_states.json and data_bundle.js with zero rounding (0 diffs on all 55 other columns) [S]. | Files created/changed: energy_scores_all_states_v3.csv (root, DATA/ENERGY), energy_states.json, data_bundle.js. | Numbers changed (old -> new): Gujarat IT 0.0% -> 0.035%, Net/Gross 1.6% -> 1.580% [I]; Delhi IT 0.1% -> 0.120%, Net/Gross 0.0% -> 0.000% [I]; Bihar IT 0.1% -> 0.135%, Net/Gross 0.0% -> 0.000% [I]; Uttar Pradesh IT 1.2% -> 1.190%, Net/Gross 0.2% -> 0.229% [I]; Madhya Pradesh IT 0.0% -> 0.000%, Net/Gross 0.4% -> 0.402% [I]. | Decisions and why: stored 3-decimal precision to expose sub-1% fractional loads [I]. | Conflicts touched: none. | Open issues / next step: none.

[2026-11-29 | Chat: Option 5 formatting & subnav verification | Workstreams 4, 8] Done: verified 0 diffs across all 58 columns between v3 CSV and regenerated energy_states.json / data_bundle.js [S]; updated Option 5 tooltip formatting in energy.js to display sub-1% loads with 3 decimals as stored (Gujarat IT 0.035%), never showing 0.00% when planned MW > 0 [I]; verified subnav at 1366 px and 1024 px widths with horizontal scroll [I]; extracted deleted pre-existing lines in style.css and energy.js [S]. | Files created/changed: DASHBOARD/energy.js. | Numbers changed: 0 database values altered [S]; tooltip shows 3 decimals below 1% (Gujarat IT 0.035%, Delhi IT 0.120%, Bihar IT 0.135%, UP Net 0.229%, MP Net 0.402%, MH Net 0.650%) [I]. | Decisions and why: formatted sub-1% loads to 3 decimals to avoid false 0.00% display on active DC sites [I]. | Conflicts touched: none. | Open issues / next step: none.


[2026-11-29 | Chat: Subnav two-row layout & style revert | Workstreams 4, 8] Done: shortened Option 3 and Option 5 labels and moved IT/Facility basis toggles to their own row directly under subnav, fully visible without scrolling at 1366 px and 1024 px [I]; reverted 7 pre-existing style.css edits (overflow, left, background, drop-shadow, both z-indexes) retaining only mobile relative positioning [S]; verified default Groundwater view (118 markers, 8 OE host districts) matches committed baseline [S]; confirmed Urban District Caveat intact in DISCOM legend [S]; all six acceptance checks PASS [S]. | Files created/changed: DASHBOARD/index.html, DASHBOARD/style.css. | Numbers changed: 0 database values altered [S]. | Decisions and why: stacked basis toggles under subnav to prevent off-screen overflow [I]. | Conflicts touched: none. | Open issues / next step: Safe band wording, nested sub-phase names, Odisha IT-basis record.
