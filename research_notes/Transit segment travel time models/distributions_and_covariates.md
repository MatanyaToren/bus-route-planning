# Probability distributions of bus segment running times and dwell times, and what they depend on

**How to read these notes.** Each finding carries a verification tag:

- **[full text]** — I read the paper (or its open preprint) and took the numbers from it.
- **[via review]** — reported by Büchel & Corman's 2018/2019/2020 papers or another citing paper that I read in full; I did not open the original.
- **[snippet]** — taken from an abstract or a search-result summary only. Treat numbers with this tag as unconfirmed.

Several publisher and repository sites refused automated access (Wiley, ASCE, CORE, TU Delft, PDXScholar, NAP, DOAJ, U. Chile). Where that blocked a primary source, the Gaps list says so.

Terminology used by this literature: **running time** = departure at stop *i* to arrival at stop *i+1*; **dwell time** = arrival to departure at a stop; **travel time** = running + dwell (and, in some papers, simply arrival-to-arrival). "Section" or "link" = between consecutive stops; "segment" = several sections; "DTW" = departure time window (the temporal aggregation bin).

Core references (full citations):

- Büchel, B. & Corman, F. (2020). Review on Statistical Modeling of Travel Time Variability for Road-Based Public Transport. *Frontiers in Built Environment* 6:70. DOI 10.3389/fbuil.2020.00070. https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070
- Büchel, B. & Corman, F. (2018). Modelling Probability Distributions of Public Transport Travel Time Components. 18th Swiss Transport Research Conference (STRC), Ascona. https://www.strc.ch/2018/Buechel_Corman.pdf (also https://research-collection.ethz.ch/handle/20.500.11850/263929)
- Büchel, B. & Corman, F. (2019). Bus Running Time Distributions on a Section Level. 19th STRC, Ascona. https://www.strc.ch/2019/Buechel_Corman.pdf
- Büchel, B. & Corman, F. (2022). Modeling conditional dependencies for bus travel time estimation. *Physica A* 592, 126764. DOI 10.1016/j.physa.2021.126764. https://ideas.repec.org/a/eee/phsmap/v592y2022ics0378437121009547.html
- Kieu, L. M., Bhaskar, A. & Chung, E. (2015). Public Transport Travel-Time Variability Definitions and Monitoring. *Journal of Transportation Engineering* 141(1), 04014068. DOI 10.1061/(ASCE)TE.1943-5436.0000724. Open conference version read here: Kieu, Bhaskar & Chung (2013), Empirical evaluation of public transport travel time variability, ATRF 2013. https://eprints.qut.edu.au/62975/
- Mazloumi, E., Currie, G. & Rose, G. (2010). Using GPS Data to Gain Insight into Public Transport Travel Time Variability. *Journal of Transportation Engineering* 136(7), 623–631. DOI 10.1061/(ASCE)TE.1943-5436.0000126.
- Ma, Z., Ferreira, L., Mesbah, M. & Zhu, S. (2016). Modeling distributions of travel time variability for bus operations. *Journal of Advanced Transportation* 50(1), 6–24. DOI 10.1002/atr.1314. https://research.monash.edu/en/publications/modeling-distributions-of-travel-time-variability-for-bus-operati/
- Ma, Z., Ferreira, L., Mesbah, M. & Hojati, A. T. (2015). Modeling bus travel time reliability with supply and demand data from automatic vehicle location and smart card systems. *Transportation Research Record* 2533, 17–27. DOI 10.3141/2533-03.
- Ricard, L., Desaulniers, G., Lodi, A. & Rousseau, L.-M. (2021). Predicting the probability distribution of bus travel time to move towards reliable planning of public transport services. arXiv:2102.02292. https://arxiv.org/abs/2102.02292
- Chen, X., Cheng, Z., Jin, J. G., Trépanier, M. & Sun, L. (2022). Probabilistic forecasting of bus travel time with a Bayesian Gaussian mixture model. arXiv:2206.06915; published in *Transportation Science*, DOI 10.1287/trsc.2022.0214. https://arxiv.org/abs/2206.06915
- Rodriguez-Deniz, H. & Villani, M. (2021, rev. 2022). Robust Real-Time Delay Predictions in a Network of High-Frequency Urban Buses. arXiv:2106.13576. https://arxiv.org/abs/2106.13576
- Dueker, K. J., Kimpel, T. J., Strathman, J. G. & Callas, S. (2004). Determinants of Bus Dwell Time. *Journal of Public Transportation* 7(1), 21–40. DOI 10.5038/2375-0901.7.1.2. https://digitalcommons.usf.edu/jpt/vol7/iss1/2
- Fletcher, G. & El-Geneidy, A. (2013). Effects of Fare Payment Types and Crowding on Dwell Time: Fine-Grained Analysis. *Transportation Research Record* 2351, 124–132. DOI 10.3141/2351-14. https://tram.mcgill.ca/Research/Publications/Translink_Dwell_Analysis.pdf
- Rashidi, S. & Ranjitkar, P. (2013). Approximation and Short-Term Prediction of Bus Dwell Time using AVL Data. *Journal of the Eastern Asia Society for Transportation Studies* 10, 1281–1291. DOI 10.11175/easts.10.1281. https://www.jstage.jst.go.jp/article/easts/10/0/10_1281/_article/-char/en
- Glick, T. B. & Figliozzi, M. A. (2019). Analysis and Application of Log-Linear and Quantile Regression Models to Predict Bus Dwell Times. *Transportation Research Record* 2673(10), 118–128. DOI 10.1177/0361198119848701. https://www.worldtransitresearch.info/research/7715
- Susilawati, S., Taylor, M. A. P. & Somenahalli, S. V. C. (2013). Distributions of travel time variability on urban roads. *Journal of Advanced Transportation* 47(8), 720–736. https://research.monash.edu/en/publications/distributions-of-travel-time-variability-on-urban-roads/
- Strathman, J. G., Kimpel, T. J., Dueker, K. J., Gerhart, R. L. & Callas, S. (2002). Evaluation of transit operations: data applications of Tri-Met's automated Bus Dispatching System. *Transportation* 29, 321–345. DOI 10.1023/A:1015633408953. https://link.springer.com/article/10.1023/A:1015633408953
- Wong, E. & Khani, A. (2018). Transit Delay Estimation Using Stop-Level Automated Passenger Count Data. *Journal of Transportation Engineering, Part A: Systems* 144(3). DOI 10.1061/JTEPBS.0000118. https://ascelibrary.com/doi/10.1061/JTEPBS.0000118

---

## 1. Which parametric families have been tested, and which win?

### Takeaway
No single family wins everywhere, but among unimodal two-parameter families the **lognormal is the most frequent winner for section- and segment-level bus running, dwell and travel times** (Zurich, Brisbane, Stockholm, Hirakata, Suzhou), with gamma and log-logistic usually within noise of it and the normal winning only for narrow time windows or long routes. **Mixtures (Gaussian, and better, lognormal) beat every unimodal family on in-sample criteria at section level, especially in peaks**, but they overfit at small sample sizes and their components have not been given a stable physical meaning; heavy-tailed three-parameter families (Burr XII, GEV) win in the minority of cases with very long right tails.

### Cited Findings

**Comparative studies (one row per study)**

| Study | City, data, sample | Aggregation | Candidates and fit measure | Result | Tag |
|---|---|---|---|---|---|
| Taylor (1982), *Transportation Science* 16, 507–521 | Paris, manual; 15 successive daily trips starting 8:15 | Section, one specific bus | — | Normal | [via review] [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070) |
| Jordan & Turnquist (1979), *Transportation Science* 13(3) | Chicago, in-motion bus time, AM peak | Segments | — | Shifted gamma for running time: shift = minimum motion time, gamma part = delay | [via review] [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070) |
| Uno et al. (2009) | Hirakata, Japan, GPS, whole day | Route and segments | — | Lognormal best for running time at every spatial level tested | [via review] [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070) |
| Mazloumi, Currie & Rose (2010) | Melbourne, GPS, one route, 3,351 bus runs, 6:30–18:30 | Route (and sections for the regression); whole period vs. 5-min DTW | Normal vs. lognormal; Kolmogorov–Smirnov | Narrow DTWs: normal. Wide DTWs: normal in peaks, lognormal off-peak. Running time: lognormal | [via review] [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070); [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf) |
| Xue, Jin, Lai, Ran & Yang (2011), TRB 90th Annual Meeting | Nanning, China; GPS + smart card + dispatch data; AM and PM peaks | Route and section | — | Route travel time: log-logistic. Section travel time: normal. Running time: lognormal (recommended for fit plus only two parameters) | [via review] [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf); [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070) |
| Kieu, Bhaskar & Chung (2013 ATRF; 2015 JTE) | Brisbane, Coronation Drive, 2.29 km corridor between two signalised intersections (shared lanes, 60 km/h); RFID transit-signal-priority readers; 4 months (Mar–Jun 2012), 72 working days; Route 411, 37 scheduled services | Per scheduled service (DTW = 0, same trip across days), corridor section | 23 families fitted by MLE (Beta, Birnbaum–Saunders, Burr, Chi-squared, Dagum, Erlang, Error, Exponential, Fréchet, Gamma, Gen. Pareto, Inverse Gaussian, Lévy, Logistic, Log-logistic, Lognormal, Nakagami, Normal, Rayleigh, Rician, Pareto, t location-scale, Weibull); KS test with parametric-bootstrap critical values (10,000 replications, α = 0.05), then BIC among the top five | KS passes: gamma 30/37, lognormal 29/37, normal 20/37, Burr 18/37. Lowest BIC: lognormal 14/37, normal 8/37, Burr 5/37, Weibull 3/37. Lognormal recommended | [full text] [Kieu et al. 2013](https://eprints.qut.edu.au/62975/) |
| Cats, Rufi & Koutsopoulos (2014), *Public Transport* 6(3), 215–235 | Stockholm, AVL, PM peak | Section | — | Lognormal | [via review] [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070) |
| Durán-Hormazábal & Tirachini (2016), *Research in Transportation Economics* 59, 26–39 | Santiago; smart card + GPS and a travel-time survey; all day | Passenger journeys, average length 5.6 km | — | Asymmetric fits best in most cases; log-logistic proposed | [via review] [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf) |
| Ma, Ferreira, Mesbah & Zhu (2016) | Brisbane, AVL, two routes, 6 months | Link and route; weekday/weekend; period, 60, 30, 15 (and 5) min | Normal, lognormal, logistic, log-logistic, gamma, Gaussian mixture (≤3 components); Anderson–Darling | Unimodal families perform about the same at route level; GMM "superior ... in terms of fitting accuracy, robustness, and explanatory power" | [via review] [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf); abstract [Monash](https://research.monash.edu/en/publications/modeling-distributions-of-travel-time-variability-for-bus-operati/) |
| Yan et al. (2016) | Suzhou, AVL | Route and segment, several periods | — | Route: normal in evening off-peak, lognormal in other periods; segment (evening peak): lognormal | [via review] [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070) |
| Chen & Sun (2017), *Transportation Letters* | Shenzhen, GPS, AM peak hour and off-peak | Segment | Gaussian mixtures, 1–4 components | Peak needs 3–4 components, off-peak 1–2 | [via review] [Büchel & Corman 2019](https://www.strc.ch/2019/Buechel_Corman.pdf) |
| Rahman et al. (2018) | Calgary, GPS, AM peak 6:00–9:00 | "Pseudo-horizon" (distance to an upstream GPS point) | Lognormal vs. normal | Lognormal below about 8 km, normal above | [via review] [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070) |
| Chepuri et al. (2018) | Chennai, GPS | Route | — | Normal (peak), GEV (off-peak) | [via review] [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070) |
| Chepuri et al. (2020) (probably the Mysore GPS route study in *Transportation Letters*, DOI 10.1080/19427867.2019.1595356; city and DOI come from a search snippet and are not confirmed) | — | Route | Burr, GEV, lognormal | GEV best | [via review] [Chen et al. 2022](https://arxiv.org/abs/2206.06915) |
| Harsha & Mulangi (2021) | — | — | Burr, GEV, gamma, log-logistic, lognormal, normal, Weibull | GEV best | [via review] [Chen et al. 2022](https://arxiv.org/abs/2206.06915) |
| Dai et al. (2019) | Hangzhou, GPS + smart card, 2,932 bus runs, all day pooled | Section | — | **Shifted lognormal** for link running time (shift = minimum travel time); one of the few studies with a lower bound | [via review] [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070) |
| Wong & Khani (2018) | St. Paul, MN, AVL/APC | Segments of 5–6 stops between timepoints, peak/off-peak | Cullen–Frey graphs | **Delay** (not travel time): gamma (Weibull also listed); no dwell-time family identified | [via review] [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070); abstract [ASCE](https://ascelibrary.com/doi/10.1061/JTEPBS.0000118) |
| Büchel & Corman (2018) | Zurich trolleybus line 32 (about 11 km, 6-min minimum headway), open AVL data with planned and actual arrival and departure times to the second, Oct–Nov 2017 | 1–10 consecutive sections × 0–120 min DTW; peak 16–18 h, off-peak 11–13 h | Weibull, normal, lognormal, log-logistic (gamma, logistic, Cauchy also shown); BIC rank plus visual checks; hypothesis tests deliberately not used | Lognormal best for dwell and for travel time at every aggregation, and for running time in most; gamma usually second | [full text] [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf) |
| Büchel & Corman (2019) | Zurich line 32, first 9 weeks of 2018 (chosen for stationarity), 25 sections | Section; inter-peak 10–14 h, peak 16–18 h | Normal, lognormal, Cauchy, Weibull, logistic; 1–3-component normal and lognormal mixtures. BIC averaged over 100 random subsamples of N = 500; out-of-sample Quantile Absolute Deviation (QAD, the mean absolute gap between fitted and held-out quantile functions, in seconds) | Unimodal: lognormal ranked first in 19/25 sections inter-peak and 18/25 at peak; logistic usually second. Lognormal mixtures "clearly outperform" normal mixtures with the same number of parameters. Two lognormal components are often enough inter-peak; peak sections 21–25 need more | [full text] [Büchel & Corman 2019](https://www.strc.ch/2019/Buechel_Corman.pdf) |
| Ricard et al. (2021) | Montréal (STM), 2017 weekdays; >41,000 trips on the 50 most frequent routes (from >116,000 trips on 408 routes) | **Route-level trip** travel time; DTW of 30 min, 60 min, or 5 periods/day | Cauchy, gamma, normal, lognormal, logistic, log-logistic, GMM, KDE; held-out negative log-likelihood (NLL) | Test NLL (lower is better), same-route 60-min window: log-logistic 2.72, KDE 2.73, logistic 2.74, lognormal 2.77, gamma 2.79, normal 2.82, Cauchy 2.87. Best overall: kNN (k = 13) + KDE, 2.69; kNN + log-logistic 2.70 | [full text] [Ricard et al. 2021](https://arxiv.org/abs/2102.02292) |
| Low, Khoo & Khoo (2022), *Int. J. Transportation Science and Technology*; conference version ITM Web of Conferences 36, 01011 (2021) | Klang Valley, Malaysia; AVL, 10 routes, 7 months | Route | Several, incl. Burr | Burr "most promising" | [snippet] [DOAJ](https://doaj.org/article/4c79f11e8a104d13b419833f3e4f3c21); [ITM Conf.](https://www.itm-conferences.org/articles/itmconf/pdf/2021/01/itmconf_icmsa2021_01011.pdf) |

**Other family-specific evidence**

- Burr (Type XII): in the Brisbane study it passed the bootstrap KS test in only 18/37 services but was the best fit "where bus travel time is high left skewed and long tailed"; all 5 services where Burr had the lowest BIC and the 4 where it was second were in congestion build-up and dissipation periods. [full text] — [Kieu et al. 2013](https://eprints.qut.edu.au/62975/)
- Burr for urban *road* (car) travel times in Adelaide: data showed "strong positive skew, very long upper tails, and sometimes bimodality", and Burr XII suited both links and routes. [snippet] — [Susilawati, Taylor & Somenahalli 2013](https://research.monash.edu/en/publications/distributions-of-travel-time-variability-on-urban-roads/)
- A review paper states that Taylor & Susilawati analysed Adelaide **bus** logs and found Burr better than lognormal, Weibull, gamma and generalised Pareto. [snippet; original not located] — [ITM Conf. 2021 paper](https://www.itm-conferences.org/articles/itmconf/pdf/2021/01/itmconf_icmsa2021_01011.pdf)
- Weibull was "almost always within the top 2" by BIC for *negatively* skewed services (morning congestion, when most buses are slow and a few fast ones form a left tail), but that pattern was rare: lowest BIC in 3/37 services. [full text] — [Kieu et al. 2013](https://eprints.qut.edu.au/62975/)
- Gamma and lognormal are both best for services with moderate skewness and kurtosis (|skewness| < 1, kurtosis < 3), which dominate the Brisbane data; lognormal handles the more skewed, longer-tailed cases. [full text] — [Kieu et al. 2013](https://eprints.qut.edu.au/62975/)
- Cauchy occasionally wins on BIC for Zurich sections but does badly on QAD because it fits "extreme (very high and very low) values" poorly. [full text] — [Büchel & Corman 2019](https://www.strc.ch/2019/Buechel_Corman.pdf)
- Student-t errors beat Gaussian errors for predicting bus **delay** at stops in Stockholm (log predictive score), in a Bayesian regression that also models variance and kurtosis. [snippet: abstract] — [Rodriguez-Deniz & Villani 2021](https://arxiv.org/abs/2106.13576)
- Gaussian mixture at route level overfits: in Montréal the GMM's validation NLL was 3.16 with 5 periods/day but 5.81 at 60 min and 24.96 at 30 min (training NLL 2.26 and 1.82), so the authors dropped it and concluded the route-level conditional density "is most likely not multimodal". [full text] — [Ricard et al. 2021](https://arxiv.org/abs/2102.02292)
- Gaussian mixture at link level helps: on a 20-link Guangzhou route (weekdays of December 2016; 16 weekdays to fit, 5 to test), going from K = 1 to K = 2 components in the full model with 15 observed links cut link-travel-time RMSE from 31.9 s to 17.0 s and CRPS from 12.78 to 7.93; K = 5 gave no further gain (17.1 s, 7.97). [full text; the table layout was reconstructed from text extraction, so check the row/column assignment against the PDF] — [Chen et al. 2022](https://arxiv.org/abs/2206.06915)

**Methodological findings about the comparisons themselves**

- KS and Anderson–Darling tests are invalid when the parameters are estimated from the same data; the fix is a parametric bootstrap or a train/test split. — [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070); [Kieu et al. 2013](https://eprints.qut.edu.au/62975/)
- With large AVL samples every family is rejected: testing total dwell time on Zurich line 32 against a lognormal, the KS p-value falls below 0.05 once the sample is large enough. The authors therefore rank by BIC and by an effect size in seconds. — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf)
- "The empirical data does not follow any of the candidate distributions"; the goal is a reproducible approximation, not a true law. BIC picks more mixture components as the sample grows, and mixture parameters "vary remarkably" between subsamples. — [Büchel & Corman 2019](https://www.strc.ch/2019/Buechel_Corman.pdf)
- The review's summary judgement: "the most important quality for a distribution is its reproducibility", and train/test evaluation should replace in-sample tests. — [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070)

### Inferences
- For a per-segment model built from AVL data, a **lognormal with a location shift** (minimum feasible running time) is the defensible unimodal default: lognormal is the modal winner at section level, and the shift addresses the stated physical objection that unshifted lognormals put mass on impossibly short times.
- The log-logistic deserves a place on the candidate list. It beat the lognormal on held-out likelihood in the only large out-of-sample comparison found (Montréal, route level), and its heavier right tail matches the direction in which lognormal tends to fail. Its CDF and quantile function are closed-form, as are Burr XII's (log-logistic is a special case of Burr XII).
- Studies that crown GEV or Burr compare in-sample fit of three-parameter families against two-parameter ones at route level on a handful of routes. This is weak evidence for using them per segment, where sample sizes per time bin are small; the Kieu result (Burr wins only in congestion-transition services) is the most informative.
- Rankings by in-sample KS/AD pass rates (most pre-2018 studies) and rankings by held-out likelihood (Ricard; Büchel & Corman 2019) are not comparable. The newer, out-of-sample evidence should carry more weight.
- Model selection for this project should use held-out log-likelihood, CRPS or pinball loss at the quantiles the planner needs, not goodness-of-fit p-values.

### Gaps
- **Ma et al. (2016) primary text not accessible** (Wiley 403). Exact Anderson–Darling pass rates by aggregation level, route lengths, and observation counts are unverified; everything above comes from the abstract and from Büchel & Corman's descriptions. The review itself says it "remains unclear" how many GMM components Ma et al. actually used.
- **Mazloumi et al. (2010) primary text not accessible** (ASCE 403). The sample size (3,351 runs) and conclusions are from the review; the route identity and length are unverified.
- **Xue et al. (2011)** is a TRB meeting paper; I found no open copy. An earlier secondary source describes its peak-hour route result as log-logistic, which matches the review.
- **Taylor & Susilawati's bus-specific Burr paper** (commonly cited as 2012, "Modelling travel time reliability with the Burr distribution", Procedia – Social and Behavioral Sciences) could not be located or verified; only a secondary mention was found.
- **Stable distributions**: I found no study fitting stable (Lévy alpha-stable) laws to bus travel times. They have been used for car travel times on urban roads (from memory: Fosgerau & Fukuda 2012, *Transportation Research Part C* — unverified here).
- **Harsha & Mulangi (2021)** and **Chepuri et al.** details (sample sizes, tests) are unverified; known only through a citing paper.
- Uno et al. (2009), Yan et al. (2016), Rahman et al. (2018), Dai et al. (2019): full citations and sample sizes beyond those shown were not retrieved; see the reference list of the Frontiers review.

---

## 2. How does the best-fitting form change with spatial and temporal aggregation, and when does multimodality appear?

### Takeaway
Shorter spatial units are more variable, more skewed and more often multimodal; aggregation over consecutive links pulls the distribution toward a unimodal, more symmetric shape, with lognormal still adequate up to several kilometres and normal acceptable beyond roughly 8 km in one study. Wider time windows increase skewness and kurtosis because within-day variation is mixed into the day-to-day distribution; narrow windows look more normal but leave too few observations, and one out-of-sample study found 60-minute windows better than 30-minute ones.

### Cited Findings

**Spatial aggregation**
- Zurich line 32: the coefficient of variation rises as fewer sections are aggregated, for dwell, running and travel time, in peak and off-peak; temporal aggregation shows no clear trend in CV. — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf)
- Zurich: dwell times have a clearly higher CV than running times, which are slightly higher than travel times. — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf)
- Brisbane: link travel times are often multimodal while route travel times are "rather unimodal"; the explanation offered is that a driver who is slow on one link speeds up on the next to regain the timetable, an effect that is stronger on a bus-only corridor. [via review] — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf)
- Calgary: distributions move from right-skewed to symmetric as the horizon lengthens, with a marked change at about 8 km (lognormal below, normal above); the review cautions that the boundary probably depends on network and operations. [via review] — [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070)
- Nanning is the exception: skewness and kurtosis were reported to grow with segment length, with no explanation given. [via review] — [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070)
- Hirakata: lognormal was best at every spatial level from segment to route. [via review] — [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070)
- Zurich: lognormal was the best unimodal fit for dwell and travel time "independent on the spatial and temporal aggregation" (1–10 sections, 0–120 min). — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf)
- Montréal, whole-trip level: no evidence of multimodality once conditioned on route and a 60-min window; the authors relate this to Ma et al.'s finding that multimodality decreases with spatial aggregation. — [Ricard et al. 2021](https://arxiv.org/abs/2102.02292)

**Temporal aggregation**
- Melbourne: with 5-min departure windows travel times are normal in all periods; over a whole period they are normal in the peaks and lognormal in the inter-peak and afternoon off-peak. [via review] — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf)
- Brisbane: increasing temporal aggregation (15 → 30 → 60 min → period) decreases normality; part of the within-day variability then appears as day-to-day variability. [via review] — [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070)
- Zurich: skewness and kurtosis (each scaled by its standard error) increase with the length of the time window in every scenario, and are larger in the peak than off-peak for the same aggregation. — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf)
- Montréal: held-out NLL was better at 60-min windows than at 30 min or 5 periods/day for every family except GMM. At 30 min, gamma, normal and lognormal collapsed on validation (NLL 5.98, 6.57, 5.72 against about 2.8 at 60 min) while logistic, log-logistic, Cauchy and KDE did not (2.91, 2.88, 2.96, 2.89), which the authors attribute to too few points per window. — [Ricard et al. 2021](https://arxiv.org/abs/2102.02292)
- Peak and off-peak are treated as discrete regimes in every reviewed study although the transition is continuous; no study varied spatial and temporal aggregation jointly across several cities. — [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070)

**Stationarity over the year (a hidden form of temporal aggregation)**
- Zurich section running-time percentiles are roughly stationary through 2018 except in the July/August school holidays, when the 50th and 75th percentiles drop; higher percentiles fluctuate more. Sections affected by construction show step changes lasting weeks to months and cannot be treated as stationary, so the authors restricted the fit to nine stationary weeks. — [Büchel & Corman 2019](https://www.strc.ch/2019/Buechel_Corman.pdf)
- Time-of-day dependence is section-specific: one Zurich section shows almost no change in its percentiles across the day, another shows pronounced morning and afternoon peaks, mostly in the 50th and 75th percentiles. — [Büchel & Corman 2019](https://www.strc.ch/2019/Buechel_Corman.pdf)

**When multimodality appears and why**
- Brisbane corridor: Hartigan's dip test found significant bimodality in only 2 of 37 services, both just before and after the morning peak, with many neighbouring services near the 0.05 threshold. The stated cause is "a mixture of congested and uncongested population of traffic": in the build-up and dissipation periods the corridor is free-flowing on some days and congested on others. — [Kieu et al. 2013](https://eprints.qut.edu.au/62975/)
- Mixture components are conventionally tied to traffic states, following van Lint & van Zuylen's four freeway phases (free flow, congestion onset, congestion, dissolve); Ma et al. and Chen & Sun name three bus states (free-flow, recurrent, non-recurrent). The review notes that the mapping from components to states has not been demonstrated. — [Büchel & Corman 2019](https://www.strc.ch/2019/Buechel_Corman.pdf); [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070)
- Zurich: comparing the number of components needed with section characteristics (number of traffic signals, pedestrian crossings, no-right-of-way conflicts) gave "no clear conclusion". — [Büchel & Corman 2019](https://www.strc.ch/2019/Buechel_Corman.pdf)
- More components are needed in the peak: 3–4 vs. 1–2 in Shenzhen; in Zurich two lognormal components suffice inter-peak while some sections need three at peak. — [Büchel & Corman 2019](https://www.strc.ch/2019/Buechel_Corman.pdf)
- Guangzhou: with K = 2, one cluster has longer link and trip times, **shorter headways** and larger variances (interpreted as peak operation with heavy passenger flow and congestion), the other the opposite; mixing weights vary by period of day while components are shared. — [Chen et al. 2022](https://arxiv.org/abs/2206.06915)
- Bunching as a driver: link travel times on a route show local and long-range positive correlation "because of factors like bus bunching", and conditioning on the leading bus's link times and the headway improves the predictive distribution. — [Chen et al. 2022](https://arxiv.org/abs/2206.06915)

### Inferences
- The literature's "normal vs. lognormal" disagreements are mostly an aggregation artefact: Mazloumi's normal result is for route-level times in 5-minute windows; lognormal and mixture results are for sections or for pooled periods.
- For stop-to-stop segments, which are the shortest spatial unit, expect the worst case on all three axes: highest CV, strongest skew, most frequent bi- or multimodality. Summing independent per-segment distributions gets the mean right but misstates the spread, because adjacent-link times are correlated (negatively through schedule recovery, positively through bunching and congestion).
- Plausible mechanisms for section-level multimodality that the bus literature asserts but does not test: (a) stopped or not stopped at a signal within the section, which gives a two-point delay mixture separated by roughly the red time; (b) congested vs. uncongested days; (c) whether the bus stopped at the stop at all, if dwell is included in the segment time; (d) bunched vs. regular headway states. Only (b) and (d) have direct evidence above.
- Time bins of about an hour are a reasonable starting point for a per-segment empirical model; narrower bins need pooling across neighbouring bins or a smooth time-of-day effect rather than independent fits.
- School holidays and roadworks create regime changes that a model trained on a full year will smear into fat tails or spurious modes; training windows and calendar covariates matter as much as the family.

### Gaps
- No study quantifies how often stop-to-stop bus running times are multimodal across a whole network, or attributes modes to signals. The signal mechanism is established for arterial car traffic but I did not retrieve a bus-specific source.
- No source found on stop skipping as a cause of multimodality in arrival-to-arrival segment times.
- The fraction of Brisbane links that were multimodal in Ma et al. (2016) could not be read from the primary paper.

---

## 3. Which explanatory variables matter, and how are conditional distributions modelled?

### Takeaway
Segment geometry (length, number of stops, number of signals) and time of day dominate; passenger activity, recurrent congestion, departure delay against schedule, driver and weather are significant but smaller, and day of week adds little once time of day is known. Conditional-distribution methods that have actually been applied to buses are quantile regression, kernel or nearest-neighbour conditional density estimation, period-dependent mixtures in a Bayesian model, Student-t regression and hidden-Markov dependence between consecutive links; I found no GAMLSS application and no mixture density network applied to stop-to-stop bus times.

### Cited Findings

**Magnitudes and rankings**
- Montréal, route-level trip time, weekdays of 2017, random-forest permutation importance (share of total): number of stops 51.45%, distance 17.28%, scheduled departure time 15.77%, route identifier 9.34%, week number 2.36%, day of week 2.14%, region 1.65%. — [Ricard et al. 2021](https://arxiv.org/abs/2102.02292)
- Melbourne: factors contributing to day-to-day travel-time variability are land use, route (section) length, number of traffic signals, number of bus stops, and departure delay relative to the scheduled departure time; variability is higher in the AM peak and lower off-peak; rainfall is significant only in the AM peak. [snippet] — [Mazloumi et al. 2010, abstract via ASCE](https://ascelibrary.com/doi/10.1061/%28ASCE%29TE.1943-5436.0000126)
- The same study as paraphrased by a later paper: land use (industrial vs. residential) and segment length affect travel-time variance the most. [via review] — [Ricard et al. 2021](https://arxiv.org/abs/2102.02292)
- Brisbane, stop-to-stop links, AVL + smart card: the most important predictors of link travel-time reliability (modelled through average travel time, buffer time and CV) are a recurrent congestion index, traffic signals, and passenger demand at stops. [snippet] — [Ma et al. 2015](https://journals.sagepub.com/doi/10.3141/2533-03)
- Earlier regressions as summarised by Kieu et al.: Abkowitz & Engelstein (1983) found only link length significant for day-to-day running-time deviation; Moghaddam et al. (2011, TRR 2217) predict the standard deviation of bus travel time from mean travel time, number of signalised intersections and volume/capacity ratio. [via review] — [Kieu et al. 2013](https://eprints.qut.edu.au/62975/)
- Brisbane corridor, day-to-day CV of 30-minute average travel time: about 10% for buses (5% for Bluetooth-tracked cars) off-peak, rising to as much as 35% (40% for cars) during congestion build-up and dissipation, and falling again in the fully congested morning peak. Route-level vehicle-to-vehicle CV within a 2-hour window reaches about 70% in peaks. — [Kieu et al. 2013](https://eprints.qut.edu.au/62975/)
- Zurich: peak-period CV exceeds off-peak CV at every aggregation level; school summer holidays lower the median and 75th percentile. — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf); [Büchel & Corman 2019](https://www.strc.ch/2019/Buechel_Corman.pdf)
- Driver: at TriMet (Portland), operators are "an important source of running time variation after controlling for such factors as route design, time of day and direction of service, and passenger activity", estimated with a fixed-effects model. [snippet: abstract] — [Strathman et al. 2002](https://link.springer.com/article/10.1023/A:1015633408953)
- Driver, for dwell only: driver experience and gender were not significant in a Vancouver dwell model (t = −0.19 and −0.65). — [Fletcher & El-Geneidy 2013](https://tram.mcgill.ca/Research/Publications/Translink_Dwell_Analysis.pdf)
- Weather: Melbourne trams — precipitation and air temperature were the only significant weather variables, and each additional millimetre of peak-period rain adds roughly 8 s to average travel time. [snippet] — [J. Traffic and Transportation Engineering 2015, via DOAJ](https://doaj.org/article/6170c8dc41524b87bcad53c81059417a)
- Weather: Dublin buses — rising precipitation, wind and temperature are associated with longer journey times, varying by season and route type; weather explains more variation on weekdays than weekends. [snippet] — [French & O'Mahony 2021](https://www.tara.tcd.ie/items/ee0d3f24-8149-4139-9e62-48e2caed78f6)
- Weather: Puget Sound, three years of AVL and rainfall — route-level delay differs between dry trips and light or moderate rain, but not in heavy rain. [snippet] — [Bleich thesis via CORE](https://core.ac.uk/download/32434198.pdf)
- Headway and the bus ahead: adding the leading bus's link travel times and the headways to the conditioning set (Model C vs. A and B) gives the best predictive distributions on every metric. — [Chen et al. 2022](https://arxiv.org/abs/2206.06915)
- Upstream state: on Zurich trolleybus data, modelling conditional dependence between consecutive section running times and between consecutive dwell times (hidden Markov chain) improves segment-level distribution fit, measured by Wasserstein distance, by an average of 26% for running times and 29% for dwell times over plain convolution of independent section distributions. [snippet: abstract] — [Büchel & Corman 2022](https://ideas.repec.org/a/eee/phsmap/v592y2022ics0378437121009547.html)
- Infrastructure: qualitatively, running time depends on bus lanes, signal priority and traffic conditions, plus driver behaviour, weather and schedule quality; the review states that the literature does not quantify the individual contributions. — [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070)

**Conditional-distribution methods applied to buses**
- Similarity-based density estimation: select past trips of the same route in the same departure window, or the k nearest neighbours in feature space, then fit a parametric family or KDE. kNN (k = 13) + KDE gave the best held-out NLL (2.69). A random forest read as a Gaussian with constant variance scored 2.80 at nearly the same point accuracy, which the authors use to show that input-dependent variance matters. Validation NLL stops improving beyond k ≈ 13. — [Ricard et al. 2021](https://arxiv.org/abs/2102.02292)
- Discretised classification: per-route logistic regression over travel-time bins, smoothed to a density (LR-PC), test NLL 2.70. — [Ricard et al. 2021](https://arxiv.org/abs/2102.02292)
- Mixture density networks: discussed and set aside because they "perform poorly when the size of the dataset" is small. — [Ricard et al. 2021](https://arxiv.org/abs/2102.02292)
- Bayesian mixture with covariate-dependent weights: a multivariate Gaussian mixture over the stacked link travel times of two consecutive buses plus their headways, with components shared across the day and mixing weights specific to each period, fitted by MCMC. — [Chen et al. 2022](https://arxiv.org/abs/2206.06915)
- A follow-up direction: a neural network that outputs the parameters of a time-varying Gaussian mixture for all running buses ("deep structured Gaussian" model). [snippet] — [TRID record](https://trid.trb.org/View/2681773)
- Heavy-tailed regression: Bayesian Student-t regression for stop-level delay with flexible mean, variance and kurtosis, using spatiotemporal features from upstream stops and previous trips and Gaussian processes over date/time; reported to capture hour-of-day and weekday variation and to give tail probabilities such as P(delay > threshold). [snippet: abstract] — [Rodriguez-Deniz & Villani 2021](https://arxiv.org/abs/2106.13576)
- Quantile regression as a meta-model on top of a point predictor of bus arrival time, motivated by heteroscedastic errors. [snippet] — [O'Sullivan, Pereira, Zhao & Koutsopoulos, UCL repository](https://discovery-pp.ucl.ac.uk/id/eprint/1502220/1/QRbus.pdf)
- Quantile regression on sparse bus probe data to show how contextual factors such as day of week shift journey-time quantiles. [snippet] — [Bejan et al., ITSC 2010](https://www.cl.cam.ac.uk/~arb33/papers/BejanAEtAl-StatisticalModellingAndAnalysisOfSparseBusData-ITSC2010.pdf)
- Quantile regression for dwell time, justified by heteroscedastic residuals in linear dwell models. [snippet] — [Glick & Figliozzi 2019](https://www.worldtransitresearch.info/research/7715)
- Distributional regression with a non-normal family, for cars: Burr regression of arterial travel-time variability on link length, congestion index and degree of saturation (Adelaide GPS probe data). [snippet] — [Susilawati et al., ATRF 2011, TRID](https://trid.trb.org/view/1138225)

### Inferences
- The Montréal importance ranking is across 50 routes, so "number of stops" and "distance" mostly encode which route it is. Within a fixed segment, the usable covariates reduce to time of day, calendar (school holiday, week of year), and upstream state; day of week among weekdays contributes little.
- The variables with the clearest evidence of changing the *shape* and not only the mean are time of day relative to the congestion transition (bimodality, Burr-type tails), headway to the leading bus, and delay at the start of the segment. The last two are operational states known only at query time; for a planner working from historical data they must be marginalised, which is itself a source of mixture structure.
- A per-segment model of the form "family parameters as smooth functions of time of day, with partial pooling across segments" is what GAMLSS or a hierarchical Bayesian model would provide. The absence of bus applications means there is no published benchmark for it, not that it is unsuitable.
- Nearest-neighbour or kernel conditional estimation performed as well as the best parametric family in the one head-to-head test, at whole-trip level with roughly 800 trips per route. At stop-to-stop level with a year of AVL data per segment, an empirical-quantile or KDE representation per segment and hour bin is a credible baseline that a parametric model has to beat.

### Gaps
- **GAMLSS**: no application to bus running or dwell times found.
- **Mixture density networks** for stop-to-stop bus time distributions conditioned on covariates: none found; only the negative remark in Ricard et al. and the TRID record above.
- **Bayesian hierarchical (partial-pooling) models across segments** for bus running-time distributions: none found beyond Chen et al.'s single-route mixture.
- **Effect sizes** for bus lanes and signal priority on the *distribution* (not the mean) of segment running time: not found; the Frontiers review confirms the gap.
- **Passenger load** effect on running time: not found in a retrievable source. From memory, the regression literature of El-Geneidy and co-authors (e.g. El-Geneidy, Horning & Krizek 2011, *J. Advanced Transportation* 45(1), 66–79; Diab & El-Geneidy 2013) reports per-passenger and per-stop running-time coefficients — unverified here because the McGill repository link redirected.
- **Driver share of variance**: Strathman et al. (2002) report operator fixed effects, but I could not retrieve the magnitude.
- **Coefficients in Mazloumi et al. (2010)** and **Ma et al. (2015)** are unverified beyond the list of significant variables.
- **Holiday effect** quantified for buses: only the qualitative Zurich observation above.
- The O'Sullivan et al. and Cats et al. (Stockholm riding-time deviation regression, TU Delft repository) PDFs returned 403; details are snippet-level.

---

## 4. Dwell-time distributions and models

### Takeaway
Dwell time is usually modelled as a regression on boardings, alightings, load and special events (about 2–4 s per boarding at the front door, about 0.5–2 s per alighting, tens of seconds for a wheelchair ramp or lift), and the few distributional studies mostly find a right-skewed law, **lognormal most often**, with heavier-tailed alternatives (Wakeby, Pearson VI) sometimes better. No reviewed study models the point mass at zero from skipped stops or a positive lower bound from door cycle time; dwell is the most variable component of travel time and absorbs schedule holding.

### Cited Findings

**Distributional fits**

| Study | Data | Result | Tag |
|---|---|---|---|
| Rajbhandari, Chien & Daniel (2003) | New Jersey, APC, stop level | Lognormal | [via review] [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070) |
| Koshy & Arasan (2005) | Chennai, video, 1-h windows | Normal | [via review] [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070) |
| Li, Duan & Yang (2012), *J. Modern Transportation* 20(3) | Changzhou BRT, on-board survey, 6:30–18:00 | Lognormal | [via review] [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf) |
| Khoo (2013), *J. EASTS* 10, 1489–1500 | Klang Valley, video + manual, chi-squared tests | Pearson VI best in peak and off-peak and for both fare systems; Weibull for less crowded platforms | [via review] [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf) |
| Rashidi & Ranjitkar (2013) | Auckland, AVL, selected routes | Wakeby (five parameters) beat lognormal in peak and off-peak; lognormal satisfactory; normal unsuitable | abstract [J-STAGE](https://www.jstage.jst.go.jp/article/easts/10/0/10_1281/_article/-char/en); [via review] [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070) |
| Jiang & Yang (2014), IEEE ITSC | Shanghai, video, 3 stops, peaks | Erlang | [via review] [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf) |
| Wong & Khani (2018) | St. Paul, AVL/APC | No family identified (Cullen–Frey inconclusive) | [via review] [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070) |
| Büchel & Corman (2018) | Zurich line 32, Oct–Nov 2017 | Lognormal best at every spatial (1–10 stops) and temporal (0–120 min) aggregation; gamma second, Cauchy second for single stops | [full text] [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf) |

- "The majority of research conducted on distribution of bus dwell time proposed lognormal distribution function as the best fit approximation"; rare events such as lift operation make the distribution heavily right-skewed. [snippet] — [Rashidi & Ranjitkar 2013](https://www.jstage.jst.go.jp/article/easts/10/0/10_1281/_article/-char/en)
- "None of the publications investigating distributions of dwell times incorporated a lower bound greater than zero", although door operation sets a physical minimum; no systematic study of dwell-time aggregation exists. — [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070)
- Dwell has the highest CV of the three components, for two stated reasons: early buses wait at certain stations until scheduled departure, so dwell contains a buffer; and "there is a massive difference in dwell time if just one or no passenger boards the vehicle at a stop". — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf)
- Share of travel time: about 25% on Zurich line 32 (running time about 75%); "up to 26%" in the dwell literature. — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf); [Fletcher & El-Geneidy 2013](https://tram.mcgill.ca/Research/Publications/Translink_Dwell_Analysis.pdf)

**Regression (mean) models**
- TCQSM-style form: dwell = P_a·t_a + P_b·t_b + t_oc (door open/close), extended with a crowding friction factor and a term for unexpected activities such as wheelchair lift use; the TCQSM form assumes no fare payment at any door. — [Fletcher & El-Geneidy 2013](https://tram.mcgill.ca/Research/Publications/Translink_Dwell_Analysis.pdf)
- Dueker et al. (2004): archived AVL/APC data at stop level from TriMet (Portland) give enough observations to study rare events; determinants are passenger activity, lift operations, low-floor buses, time of day and route type. [snippet: abstract] — [Dueker et al. 2004](https://digitalcommons.usf.edu/jpt/vol7/iss1/2)
- Dueker et al. define crowding as load above 85% of capacity and include a friction term. [via review] — [Fletcher & El-Geneidy 2013](https://tram.mcgill.ca/Research/Publications/Translink_Dwell_Analysis.pdf)
- Vancouver (TransLink), three high-frequency routes, manual counts, 1,764 dwells, peak period. "Traditional" model (APC-like variables), R² = 0.58: constant 9.42 s; front-door boarding 3.11 s; front-door alighting 1.86 s; door-2 boarding 0.60 s, alighting 0.97 s; door-3 boarding 1.46 s, alighting 0.97 s; total passengers squared −0.013; load (% of capacity) −0.181 and its square +0.002; AM and PM peak dummies not significant. — [Fletcher & El-Geneidy 2013](https://tram.mcgill.ca/Research/Publications/Translink_Dwell_Analysis.pdf)
- Same study, "expanded" model, R² = 0.86: constant 6.87 s; front-door boarding by fare type — prepaid 2.23 s, magnetic swipe 3.03 s, cash 4.21 s; wheelchair event +38.5 s; stroller +5.5 s; bike +3.8 s; and each second of non-passenger dwell ("Dwell_Difference": time points, mid-route driver changes) adds 0.909 s. — [Fletcher & El-Geneidy 2013](https://tram.mcgill.ca/Research/Publications/Translink_Dwell_Analysis.pdf)
- Crowding (load > 70% of capacity) raised service time per passenger from 3.69 to 5.35 s on route 5 and from 3.58 to 4.06 s on route 9, but lowered it by 0.41 s on route 99, which has all-door boarding. — [Fletcher & El-Geneidy 2013](https://tram.mcgill.ca/Research/Publications/Translink_Dwell_Analysis.pdf)
- Boardings and alightings have a nonlinear effect with economies of scale, and using only stop-level data can significantly bias the boarding and alighting coefficients (an earlier TriMet paper by the same authors, about 2017, *Transportation Research Record*; exact record not confirmed). [snippet] — [Glick & Figliozzi, PSU record](https://pdxscholar.library.pdx.edu/cengin_fac/476)
- Linear dwell regressions usually violate homoscedasticity; log-linear models partly correct this and quantile regression avoids the assumption. [snippet] — [Glick & Figliozzi 2019](https://www.worldtransitresearch.info/research/7715)
- Structural decomposition used in Hangzhou: station dwell = queueing time to enter the stop + passenger loading/unloading time + time to merge back into traffic, assumed independent of a shifted-lognormal link running time. [via review] — [Chen et al. 2022](https://arxiv.org/abs/2206.06915)
- Dependence: dwell times at consecutive stops of the same bus are correlated and have operation-specific dependencies; modelling them improves segment-level dwell distribution fit by 29% (Wasserstein). [snippet: abstract] — [Büchel & Corman 2022](https://ideas.repec.org/a/eee/phsmap/v592y2022ics0378437121009547.html)

**Zero dwell and skipped stops**
- Standard practice is to delete them: stop records with zero passenger movements or zero dwell were removed before estimation, as were terminus stops "as they generally have extra time". — [Fletcher & El-Geneidy 2013](https://tram.mcgill.ca/Research/Publications/Translink_Dwell_Analysis.pdf)

**Tram and light rail**
- Light-rail dwell has been found lognormal-type, with means of 16–31 s off-peak and 21–37 s in the peak across systems. [snippet] — [Journal of Public Transportation 1(2)](https://digitalcommons.usf.edu/jpt/vol1/iss2/3)
- Nantes tramway, on-board counting data: boarding and alighting volumes and on-board load all significantly affect dwell. [snippet] — [Urban Rail Transit 2020, DOI 10.1007/s40864-020-00128-1](https://link.springer.com/article/10.1007/s40864-020-00128-1)
- Zagreb trams: at low passenger volumes door opening and closing mechanics dominate dwell; at higher volumes the number of doors matters more. [snippet] — [Applied Sciences 12(1), 84](https://mdpi.com/2076-3417/12/1/84)

### Inferences
- With AVL data but no passenger counts, dwell cannot be predicted from boardings; it has to be represented as a distribution conditional on stop and time of day. The evidence supports a **hurdle structure**: P(bus does not stop), plus a shifted right-skewed law (lognormal, or gamma) for positive dwell with a floor near the door cycle time. This is an inference from the review's lower-bound remark, the Zurich "one or no passenger" remark and the data-cleaning practice; no paper fits such a model.
- The Wakeby and Pearson VI results say the lognormal's right tail is too light when lifts, ramps, cash fares and holding are present. A two-component mixture (ordinary service plus rare long event) is a simpler way to get the same tail than a five-parameter family.
- Because 0.909 s of every non-passenger second passes straight into dwell, stops used as timing points or relief points have a different dwell law from ordinary stops and should not share parameters with them.
- Many AVL feeds record only arrival or only departure per stop. In that case dwell cannot be separated and the natural unit is departure-to-departure or arrival-to-arrival time, which inherits the zero-dwell mixture and the holding effect; this argues for mixture or empirical representations at segment level.

### Gaps
- **Dueker et al. (2004) coefficients not verified.** From memory, the paper reports roughly 3.5 s per boarding, 1.7 s per alighting, about 60 s for a lift operation, a mean dwell near 12 s and a small low-floor reduction, on about 350,000 stop records with dwells above 180 s excluded. The PDF (PDXScholar) returned 403; check the open copy at https://digitalcommons.usf.edu/jpt/vol7/iss1/2 before quoting any of these numbers.
- **TCQSM default values** (seconds per boarding by fare type and door configuration; door open/close time of 2–5 s) are not sourced here.
- **Zero-inflated or hurdle dwell models**: none found for bus or tram.
- **Glick & Figliozzi (2019) quantile coefficients** (seconds per boarding at the median vs. upper quantiles) not retrieved; the dissertation PDF exceeded the fetch size limit.
- Sample sizes and goodness-of-fit statistics for Rashidi & Ranjitkar, Khoo, Li et al., Rajbhandari et al. were not retrieved.
- The light-rail lognormal result is snippet-level; authors and year of that JPT 1(2) article were not confirmed.

---

## 5. How schedule and timetable effects distort the distribution

### Takeaway
Holding early buses at timing points censors the early side of the departure distribution at those stops, moves variability out of travel time and into dwell, and induces negative dependence between consecutive segments as drivers recover time; none of the distribution-fitting studies models these mechanisms explicitly, and the review lists it as an open problem. Most distribution papers model travel or running time; a minority model delay (schedule deviation), where gamma and Student-t forms have been used.

### Cited Findings
- Definition: "synchronization time" is the time early buses spend waiting at control points to return to schedule; holding "reduces the variation of the departure time at the control points" and alters the day-to-day variability of the running and dwell components. The review recommends research on control strategies, buffers and holding points. — [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070)
- Early buses waiting at timing points give travel time a longer left tail than running time (attributed to Mazloumi et al. 2010). [via review] — [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070)
- Zurich: "buses which are ahead of schedule wait at certain stations until their scheduled departure time. The dwell time has a certain buffer and hence varies strongly. The travel time on the other hand is smoothed." — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf)
- Schedule recovery between links: a driver who is slow on one link speeds up on the next to regain the timetable, which is the offered reason why multimodal link distributions become unimodal at route level; the effect is stronger on bus-only corridors. [via review] — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf)
- Departure delay relative to schedule at the start is one of five significant contributors to travel-time variability in Melbourne. [snippet] — [Mazloumi et al. 2010](https://ascelibrary.com/doi/10.1061/%28ASCE%29TE.1943-5436.0000126)
- Non-passenger dwell at time points and driver-change points is explicit in fine-grained data and enters dwell almost one-for-one (coefficient 0.909); terminus stops are excluded from dwell models because they carry layover. — [Fletcher & El-Geneidy 2013](https://tram.mcgill.ca/Research/Publications/Translink_Dwell_Analysis.pdf)
- Recovery time: scheduled recovery times at TriMet were "generally (though not universally) excessive". [snippet: abstract] — [Strathman et al. 2002](https://link.springer.com/article/10.1023/A:1015633408953)
- Practice guidance: scheduled running time plus recovery should ideally be based on an extreme value such as the 95th-percentile running time, which AVL data make measurable; without data, agencies use a fixed percentage. [snippet] — [TCRP Report 113, ch. 6](https://nap.nationalacademies.org/read/13907/chapter/6)
- Recovery time definition used by the TCQSM: time added to expected running time to absorb journey-time variation and allow a short break before the next departure. — [Kieu et al. 2013](https://eprints.qut.edu.au/62975/)
- Selection effect in AVL archives: filtering to regular trips (dropping short-turns and detours) means extreme delays "need to be interpreted with care as buses with high delays are often subject to some dispatch measure". — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf); [Büchel & Corman 2019](https://www.strc.ch/2019/Buechel_Corman.pdf)
- The service's scheduled time shifts with period: scheduled travel time of the same route differs between peak and off-peak, and express and local patterns on the same corridor differ by design, so pooling them inflates vehicle-to-vehicle variability (0–40% CV across all buses on the Brisbane corridor). — [Kieu et al. 2013](https://eprints.qut.edu.au/62975/)

**What is being modelled: travel time or delay?**
- Running time and dwell time separately, from planned and actual arrival and departure times: Büchel & Corman 2018, 2019, 2022. — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf)
- Corridor travel time between two signalised intersections (not stop events, so little direct holding effect): Kieu et al. — [Kieu et al. 2013](https://eprints.qut.edu.au/62975/)
- Whole-trip travel time conditional on the timetable features (scheduled departure time, stops, distance): Ricard et al. — [Ricard et al. 2021](https://arxiv.org/abs/2102.02292)
- Link travel time between stop arrivals together with headways: Chen et al. (the trajectory figure is drawn from observed arrival times at stops, so the link time appears to include the upstream dwell). — [Chen et al. 2022](https://arxiv.org/abs/2206.06915)
- Delay: Wong & Khani model segment-level traffic delay between timepoints (gamma) and separate it from dwell delay. [snippet] — [Wong & Khani 2018](https://ascelibrary.com/doi/10.1061/JTEPBS.0000118)
- Delay: Rodriguez-Deniz & Villani model stop-level delay with Student-t errors. [snippet] — [Rodriguez-Deniz & Villani 2021](https://arxiv.org/abs/2106.13576)

### Inferences
- A fitted segment travel-time distribution is conditional on the operating policy that produced the data. Under schedule-based holding with an early-departure ban, segment time measured departure-to-departure is approximately max(scheduled departure, arrival + passenger dwell) − previous departure: the lower part of the distribution piles up at the scheduled value and depends on how early the bus arrived. That is a state-dependent point mass, which no smooth unimodal family reproduces.
- The cleanest decomposition for a historical model is therefore: running time (departure *i* to arrival *i+1*), which is mostly physical and transfers across timetable changes; passenger dwell; and holding, which is a deterministic function of schedule deviation at timing points. Modelling arrival-based running time and treating holding as a rule keeps the learned distributions valid when the timetable changes.
- Whether to model travel time or delay: delay distributions are tied to a specific timetable's slack and become invalid when the timetable is revised; running-time distributions are not. For passengers, however, what matters is departure and arrival relative to the published times, so the planner needs both the running-time law and the holding rule.
- Schedule recovery implies negative correlation between consecutive segment times conditional on lateness; bunching and congestion imply positive correlation. Both exist in the data, so the sign of the net dependence is route- and policy-specific.
- AVL archives under-represent the extreme right tail because badly delayed trips are short-turned, detoured or cancelled. Tail quantiles estimated from "regular trips only" are optimistic for passengers.

### Gaps
- No study found that fits a censored or mixed discrete-continuous distribution to departure times or segment times at timing points, or compares distributions at timing points with those at ordinary stops.
- Search results mentioned studies in which drivers of late buses shorten the upcoming running time (with heterogeneous behaviour) and adjust dwell at time points according to arrival deviation, and in which terminal deviations propagate downstream. I could not tie these statements to a specific retrievable paper (candidate sources returned 403), so they are not cited above.
- Cats, Rufi & Koutsopoulos (2014) on the number and location of time-point stops (Stockholm) and the Stockholm riding-time deviation regressions were not accessible.
- TCRP Report 113 could not be read directly (403); its 95th-percentile statement is snippet-level, and any 85th-percentile scheduling rule is unsourced here.
- No empirical evidence found on how headway-based (as opposed to schedule-based) holding changes segment distributions.

---

## 6. Reliability metrics and how well each family reproduces the tails

### Takeaway
The metrics in use are the standard deviation and coefficient of variation, percentile spreads (T90−T10), buffer time or buffer index built on the 95th percentile, and exceedance probabilities computed from a fitted density; scheduling practice also keys recovery time to the 95th percentile. Almost no bus study evaluates families by tail-quantile error; the indirect evidence is that normal and plain lognormal understate the right tail in congested-transition periods and at stops with rare long events, and the 2020 review names tail behaviour as an unaddressed gap.

### Cited Findings
- Common measures: standard deviation, buffer time and buffer index, T90−T10, and CV; Kieu et al. use CV = SD/mean throughout so that corridors with different means can be compared. — [Kieu et al. 2013](https://eprints.qut.edu.au/62975/)
- The journal version computes "probability indicators" of variability directly from the fitted lognormal density. [snippet: abstract] — [Kieu et al. 2015](https://research.polyu.edu.hk/en/publications/public-transport-travel-time-variability-definitions-and-monitori/)
- Why a density is wanted in planning: timetables are set to minimise the chance that a journey exceeds the scheduled time, so operators need P(travel time > threshold). — [Kieu et al. 2013](https://eprints.qut.edu.au/62975/)
- Link-level reliability in Brisbane was modelled through three dependent variables: average travel time, buffer time and CV. [snippet] — [Ma et al. 2015](https://journals.sagepub.com/doi/10.3141/2533-03)
- Observed CV magnitudes: about 10% off-peak and up to 35% in congestion transitions for the day-to-day CV of 30-minute average bus travel time on a 2.29 km corridor. — [Kieu et al. 2013](https://eprints.qut.edu.au/62975/)
- Tail fit, Zurich sections: the out-of-sample quantile deviation (QAD) is dominated by the tails ("a major part of the QAD value usually comes from the tails"); the authors treat QAD below 4 s as good; QAD is much larger at peak on the sections with strong peak effects (11–14, 21–25), and those are the sections where extra lognormal components help. — [Büchel & Corman 2019](https://www.strc.ch/2019/Buechel_Corman.pdf)
- Tail fit, explicit disclaimer: the 2018 Zurich study "does not imply any statement on extreme values of travel times", and visual fitting put no emphasis on extremes. — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf)
- Physical-support problems: normal distributions give negative times; unshifted lognormals give positive probability to physically impossible small times, as does every family unbounded on the left. — [Büchel & Corman 2018](https://www.strc.ch/2018/Buechel_Corman.pdf)
- Where heavy-tailed families are needed: Burr wins exactly in the congestion build-up and dissipation services, where the distribution is highly skewed and long-tailed; lognormal is in the top two alongside Burr in several of those services. — [Kieu et al. 2013](https://eprints.qut.edu.au/62975/)
- Burr XII is convenient for percentile metrics because its CDF is an explicit algebraic function and therefore invertible in closed form. [snippet] — [Taylor 2017, *Transportation Research Part B* 97, 50–63](https://ideas.repec.org/a/eee/transb/v97y2017icp50-63.html)
- Held-out likelihood, which is sensitive to tail misfit, ranks the heavier-tailed logistic and log-logistic above lognormal, gamma and normal at route level (2.72–2.74 vs. 2.77, 2.79, 2.82). — [Ricard et al. 2021](https://arxiv.org/abs/2102.02292)
- Student-t beats Gaussian for stop-level delay and allows tail statements such as the probability that delay exceeds a threshold. [snippet] — [Rodriguez-Deniz & Villani 2021](https://arxiv.org/abs/2106.13576)
- A GEV-based approach on a Mysore route proposes the GEV shape parameter itself as a descriptor of variability, alongside a reliability buffer index. [snippet; authorship not confirmed, probably Chepuri et al. 2020] — [Transportation Letters, DOI 10.1080/19427867.2019.1595356](https://informahealthcare.com/doi/abs/10.1080/19427867.2019.1595356)
- Distribution-level scoring rules used for buses: continuous ranked probability score and log score (Chen et al.), negative log-likelihood (Ricard et al.), Wasserstein distance (Büchel & Corman 2022), QAD (Büchel & Corman 2019). — [Chen et al. 2022](https://arxiv.org/abs/2206.06915); [Büchel & Corman 2019](https://www.strc.ch/2019/Buechel_Corman.pdf)
- The review's recommendation: give more attention to distribution tails and extraordinary events, which current models do not address. — [Büchel & Corman 2020](https://www.frontiersin.org/articles/10.3389/fbuil.2020.00070)
- Higher percentiles are less stable over the year than the median in Zurich section data. — [Büchel & Corman 2019](https://www.strc.ch/2019/Buechel_Corman.pdf)

### Inferences
- For reliability-aware routing the quantity of interest is an upper quantile or an exceedance probability of a *sum* of segment and dwell times, so the model should be judged on quantile calibration at, say, the 80th–95th percentiles of both single segments and multi-segment sums, on held-out days. None of the family comparisons above report this.
- Expected ordering of right-tail weight among the candidates: normal < gamma < lognormal < log-logistic ≈ Burr XII (power-law tail). The evidence that logistic-type and Burr families win where tails are long suggests a plain lognormal will understate the 95th percentile in peak-transition periods; a two-component lognormal mixture is the alternative with the most direct section-level support.
- Because upper percentiles are non-stationary and archives are censored by dispatch actions, an empirical 95th percentile from one season is itself a noisy and optimistic target. Some shrinkage across neighbouring time bins or segments is needed regardless of family.
- A non-parametric representation (stored quantiles or histogram per segment and time bin) reproduces tail percentiles by construction up to sampling error and avoids the family question, at the cost of needing more data per cell and a separate rule for convolution along a path. It is the natural benchmark for any parametric choice.

### Gaps
- No study found that tabulates, by family, the error in the 95th percentile, buffer time index or planning time index of bus segment times. This is the main evidence gap for the stated use case.
- The exact definitions used in the bus papers for buffer time and buffer index were not retrieved; the customary definitions (buffer time = T95 − mean; buffer index = buffer time / mean; planning time index = T95 / free-flow time) come from the road-reliability literature and are unsourced here.
- The specific "probability indicators" defined in Kieu et al. (2015) were not readable (paywalled journal version).
- No source retrieved on extreme-value (peaks-over-threshold) modelling of bus delays.
