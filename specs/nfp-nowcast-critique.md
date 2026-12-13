# First-pass methodological review: CES–QCEW latent-employment payroll nowcast

The design is a credible member of the real-time multi-release measurement-error family. It goes beyond public practice by producing coherent densities for the first print, the later prints, the revisions and QCEW-anchored truth. As specified, though, its observation layer is wrong in ways that bias the headline density and the revision products. Same-rank "cohort growth" does not match how CES chains its estimates. The single white-noise sample-error state contradicts BLS's own published standard errors. The QCEW, benchmark-pin and seasonal channels misread how those products are built. These are "fix an error" items and should come before any arm comparison; most of the registered alternatives matter less than they do.

## TL;DR
- **Position.** Joint, coherent first-print, revision and truth densities from two official sources go beyond published practice. Fed and academic work usually targets either first-release nowcasts or "true" growth, rarely both. The design ignores standard tools that the real-time-data and repeated-survey literatures use: growth defined within a vintage, sampling errors that are autocorrelated and nested across prints, QCEW seam effects, drifting means and fat-tailed state shocks, and long backtests on archived vintages.
- **Errors.** The fixes with the highest expected value are:
  - F1: cohort growth versus CES chaining.
  - F2–F3: the sampling error of the monthly change has lag-one autocorrelation of about −0.27 to −0.30 according to BLS's SE tables, and it is nested across prints.
  - F4: variance-inflation masking adds a spurious −log σ for every masked observation.
  - F5: the "honest truth interval" test is inverted.
  - F6: re-centring priors on the full history leaks the future.
  - F7: a 24-origin protocol cannot detect realistic differences, and GW is misapplied.
  - F8: the month-in-quarter QCEW noise pattern is backwards, and the vintage bias is missing.
  - F12: the preliminary-benchmark pin carries almost no information on the scope wedge.
- **Answers.**
  - Merge continuing-units growth and birth-death into one latent growth, with the published birth-death contribution as a known offset.
  - Replace the common η with a nested, serially correlated sampling-error block or a news-noise increment form.
  - Drop the NSA channel in C1, and drop or hard-code the scope wedge.
  - Bring in the consensus by entropic tilting or as a noisy signal, not a pool.
  - Judge arms on hundreds of archived-vintage origins using fixed-smoothing DM tests and a model confidence set.

## Reading conventions and verified institutional facts

**Readings adopted where the description is silent:**
- In C5, "variance inflated by 10^6" is read as multiplying the observation's own, parameter-dependent variance ω σ². If it multiplies a fixed constant instead, F4 shrinks to a small gain-leak issue.
- A print-v level is the one published in the release that first carries print v.
- The C2.2 pins are built from NSA levels, since the benchmark is NSA.

**Facts verified from primary sources as of 13 December 2026:**
- **Birth-death.**
  - BLS changed the ARIMA component of the net birth-death model to use current sample information each month. The change took effect with the January 2026 estimates, released 11 February 2026 after a delay from 6 February.\[1\]\[2\]\[3\]\[4\]
  - It is the method BLS first applied to the April–October 2024 post-benchmark months.\[5\]\[6\]
  - The same modified BD forecast is used in the two following monthly revisions without updating (BLS CES Birth-Death page and FAQ Q9; Employment Situation, January 2026).\[2\]\[7\]
- **Benchmarks.**
  - **March 2024.** Preliminary −818k.\[8\] Final −589k SA / −598k NSA (February 2025).\[9\]\[10\]
  - **March 2025.** Preliminary −911k (9 September 2025). Final −898k SA / −862k NSA, of which total private −864k SA / −845k NSA (11 February 2026).\[4\]\[8\]\[11\]
  - **March 2026.** Preliminary −79k total nonfarm and −178k total private (28 August 2026), implying government +99k.\[12\]\[13\]\[14\] The final is due with the January 2027 data.\[13\]
- **Benchmark anatomy, March 2025.**
  - Actual net birth-death for April 2024–March 2025 was 985k against a forecast of 1,102k. That gap is −117k of the −862k NSA revision.\[4\]\[7\]
  - BLS left first-quarter 2025 QCEW taxi and limousine employment out of the benchmark, pending research. Including it would have raised that industry's benchmark by approximately 83,200; the industry's final NSA revision was 10,400 (BLS 2025 CES National Benchmark Article).
- **Reliability.**
  - The Employment Situation technical note (November 2026 release) gives a 90% interval of ±122,000 for the monthly change in total nonfarm. The December 2025 release gave ±136,000.\[6\]\[15\]\[16\]
  - First-preliminary SEs, total nonfarm: 74,335 (1-month), 102,690 (3-month), 170,686 (12-month).\[17\]
  - First-preliminary SEs, total private: 68,699, 95,029 and 158,272.\[17\]
  - Second-preliminary SEs, total nonfarm: 61,326, 93,329 and 162,205.\[17\]
- **Collection rates.**
  - 2024 averages were 60.4% (first closing), 89% (second) and 90.9% (third) (CRS IF13084).\[18\]
  - First-closing rates in 2026 were 69.5% (January), 57.7% (February) and 61.7% (March) (BLS OSMR).\[19\]
  - Series CEU00000000C1–C3 have been published since December 2024.\[20\]
  - The October 2025 first-preliminary and September 2025 second-preliminary values do not exist because of the lapse.\[20\]
- **2025 shutdown.**
  - Appropriations lapsed from 1 October to 12 November 2025, and there was no October Employment Situation.\[21\]\[22\]
  - The October CES first estimates came out with November on 16 December 2025, so that release had no October revisions.\[22\]\[23\]\[24\]
  - October household data were never collected.\[23\]\[25\]
  - After an extended collection window, September's initial collection rate was 80.2%.\[26\]
- **QCEW.**
  - Data are published about five months after the quarter ends.\[27\]\[28\]\[29\]
  - Q1 data are published five times (September, December, March, June, September), Q2 four times, Q3 three times and Q4 twice. Data become final with the next year's Q1.\[30\]\[31\]
  - In BLS's published examples, revisions from first publication are upward, e.g. June 2022 by +0.52%.\[32\]
  - Q2 2026 county data came out on 2 December 2026, so the newest QCEW month today is June 2026.\[33\]
- **Other 2025–26 changes.**
  - CES State and Area dropped about 900 detailed series with the January 2026 data.\[34\]
  - I found no 2025–26 notice changing the national sample design or the national seasonal method, which remains concurrent X-13ARIMA-SEATS with controls for 4- versus 5-week intervals.\[35\]

## Part 1. Position relative to the published state of the art

**Class of problem.** This is real-time signal extraction from a repeated survey with sampling error, combined with a multi-release revision model and a lagged administrative census anchor, with a density forecast of a specific future release as the target.

**Main approaches** († = bibliographic details given from standard references and not re-checked in this pass):
1. **Data-revision models.** These parameterise successive releases as news or noise relative to truth, using growth computed within each vintage:
   - Mankiw and Shapiro 1986† (Survey of Current Business 66(5)).
   - Jacobs and van Norden 2011 (doi:10.1016/j.jeconom.2010.04.010).\[36\]
   - Kishor and Koenig 2012 (doi:10.1198/jbes.2010.08169).\[36\]
   - Clements and Galvão 2023 (doi:10.1002/jae.2944).\[36\]
   - The release-augmented DFM of Anesti, Galvão and Miranda-Agrippino (Bank of England SWP 764, 2018; JAE 2022).\[37\]\[38\]
2. **Repeated-survey state-space models.** These treat sampling error as an autocorrelated process whose variances come from the design, and benchmark aggregates whose errors are correlated:
   - Bell and Hillmer 1990 (Survey Methodology 16(2)).\[39\]
   - Tiller 1992 (Journal of Official Statistics 8(2)).\[40\]
   - Pfeffermann and Tiller 2006 (doi:10.1198/016214506000000591).\[41\]
3. **Multi-source "true value" models.**
   - GDPplus: Aruoba, Diebold, Nalewaik, Schorfheide and Song 2016† (doi:10.1016/j.jeconom.2015.12.009).
   - Jacobs, Sarferaz, Sturm and van Norden 2022 (doi:10.1080/07350015.2020.1831928).\[42\]
   - Almuzara, Fiorentini and Sentana 2023 (doi:10.1108/S0731-90532023000045B001).\[43\]
   - For payrolls, Cajner, Crane, Decker, Hamins-Puertolas and Kurz 2019 (FEDS 2019-065, doi:10.17016/FEDS.2019.065; NBER w26033) combine CES and ADP-FRB in an AR(1) state space. They find that the optimal predictor of the unobserved state puts approximately equal weight on the CES and ADP-derived series. Their companion FEDS Note (20 September 2019) reports that CES alone gives a confidence interval about 20 percent wider.
4. **Early benchmarking to QCEW.**
   - Berger and Phillips 1993, Dallas Fed Southwest Economy, with two-step seasonal adjustment.\[44\]\[45\]
   - The Philadelphia Fed's quarterly early state benchmarks.\[28\]
   - BLS's quarterly-benchmarking research (Monthly Labor Review 2017), which uses only third-month QCEW levels.\[46\]
5. **Density nowcasting.** Factor models with drifting long-run growth, stochastic volatility and fat tails: Antolín-Díaz, Drechsel and Petrella 2017† (doi:10.1162/REST_a_00646) and 2024 (doi:10.1016/j.jeconom.2023.105634).\[47\]\[48\] Practitioner payroll nowcasts (consensus, ADP NER, vendor ML) are almost all point forecasts.
6. **Revision and benchmark predictability.**
   - Neumark and Wascher 1991 (JBES 9(2)): preliminary payrolls are not efficient.\[49\]
   - Haltom, Mitchell and Tallman 2005 (Atlanta Fed Economic Review 90(Q2)): past benchmark revisions help predict later ones.\[50\]
   - Aruoba 2008† (doi:10.1111/j.1538-4616.2008.00115.x).
   - Decker 2026 (NBER w34924): response and nonresponse error, not the birth-death model, drove the 2024–25 benchmark misses.\[51\]
7. **Combining with external nowcasts.**
   - Entropic tilting: Krüger, Clark and Ravazzolo 2017† (doi:10.1080/07350015.2015.1087856).
   - Kuang 2026 (arXiv:2607.05882, preprint) turns a supplied point forecast of the first release into a predictive distribution for a later release.\[36\]

**Where this design sits.** It combines families (1) and (3), anchored as in (4). Its print system resembles a Jacobs–van Norden measurement system with a common survey-error term. Its truth layer resembles the Cajner et al. state space, with QCEW in place of ADP.

**What it does that is unusual or ahead of common practice:**
- (a) One posterior yields jointly coherent predictives for three prints, the revisions between them and latent growth. No public payroll system I found does this.
- (b) QCEW enters as a monthly measurement rather than an annual pin.
- (c) The announced change is draw-based, and industries are aggregated exactly in level space.
- (d) Registered arms, fail-closed diagnostics and retained negative results.
- (e) Strict two-source discipline that keeps covariates apart from measurements.

**What others do that it ignores:**
- (i) Defining release-specific growth within a vintage (Croushore and Stark 2001, doi:10.1016/S0304-4076(01)00072-0).\[36\]
- (ii) Sampling-error autocorrelation, and variances taken from design SEs (Tiller 1992; Pfeffermann and Tiller 2006).\[41\]\[52\]
- (iii) The QCEW seam and stair-step artifacts documented by BLS.\[53\]\[54\]
- (iv) Drifting means, stochastic volatility and fat-tailed state innovations (Antolín-Díaz et al. 2024).\[48\]
- (v) Long pseudo-real-time evaluation on archived vintages.
- (vi) Tilting toward, or conditioning on, external nowcasts.
- (vii) Recent evidence that nonsampling error dominates benchmark drift (Decker 2026).\[51\]

**What is right or defensible:**
- Separating prints from truth.
- Exact Kalman marginalisation with FFBS, and refusing to score against smoothed means.
- Student-t measurement errors.
- Draw-based changes rather than exponentiated means.
- Exact level-space rollups.
- Keeping October 2025's calendar position.
- Using CRPS as the primary score.
- Pre-registration, and saying openly that the first-print point forecast may not beat baselines.
- The σ_η prior median of 0.0005 matches the published first-print SE: 68,699 / about 135.6 million private jobs ≈ 0.00051.\[17\]

## Part 2. What is wrong, stale or unsupported

**F1. Cohort growth is not the series CES publishes or revises.**
- **Claim.** CES chains each month off the prior month's level as revised in the same release. Same-rank cohort growth therefore carries earlier months' link revisions. This makes measurement errors serially correlated, mis-defines the (C1.14) revision products, and double-counts the prior month's level revision in the announced-change predictive.
- **Locus.** 2.2; (C1.7); (C1.14); A1.11; prior re-centring; the revision-calibration test.
- **Algebra.** Let l be the within-release log link. In NSA terms, E_t^(0)=E_{t−1}^(1)L_t^(0), E_t^(1)=E_{t−1}^(2)L_t^(1), and E_t^(2)=E_{t−1}^(2)L_t^(2). Concurrent SA adds a factor-revision term that behaves the same way. Then:
  - y_t^(2)=l_t^(2)
  - y_t^(1)=l_t^(1)+(l_{t−1}^(2)−l_{t−1}^(1))
  - y_t^(0)=l_t^(0)+(l_{t−1}^(1)−l_{t−1}^(0))+(l_{t−2}^(2)−l_{t−2}^(1))
- **Consequences.**
  - (a) The error in y_t^(0) contains month t−1's revision, which is minus month t−1's first-print error component. Errors in adjacent months therefore have negative covariance, contradicting the independence in (C1.7)/A1.11.
  - (b) y_t^(1)−y_t^(0) = (l_t^(1)−l_t^(0)) + [(l_{t−1}^(2)−l_{t−1}^(1))−(l_{t−1}^(1)−l_{t−1}^(0))] − (l_{t−2}^(2)−l_{t−2}^(1)). BLS's revision to month t's change is only the first term.
  - (c) The announced change equals E_{c−1}^(1)(exp(l_c^(0))−1), in which month c−1's level revision cancels exactly. The model draws y_c^(0) and y_{c−1}^(1) with no such link. That adds roughly Var(first-to-second revision of c−1) + 2·Var(second-to-third revision of c−2) to the predictive variance.
- **Size (my reasoning).** Since 2003 the mean absolute first-to-third revision has been 51,000 (CRS IF13084), which implies an SD near 64k if revisions are normal.\[18\] The added variance is plausibly (50–70k)². Against a predictive SD near 100k, that widens intervals by 10–25%, and it also contaminates the σ_0 and σ_1 estimates.
- **Remedy.** Observe within-release growth: x_t^(v)=log E_t^(v)−log E_{t−1}^(v+1) for v=0,1, and x_t^(2)=log E_t^(2)−log E_{t−1}^(2). This removes (a)–(c), as in the real-time literature. What remains linking months is the genuine sampling-error autocorrelation of F2.
- **Type.** Fix an error. Severity high, expected value highest.
- **Confidence.** High; rests on algebra and BLS documentation (link-relative estimation; the benchmark article says over-the-month sample changes are applied to the revised level).\[4\]
- **Would overturn.** Showing that the predictive and the triangle moments are in fact computed from within-release changes.

**F2. The sampling error of the monthly change is not white noise.**
- **Claim.** BLS's own SE table implies negative serial correlation in the error of the monthly change. Under white noise, η makes the 3-month SE 25% too large and the 12-month variance 2.26 times too large.
- **Locus.** (C1.6); A1.5; the truth and cumulative products; Q4.
- **Algebra.** For total private at first preliminary, SE1=68,699 and SE3=95,029. Under white noise SE3 would be 118,990 and SE12 would be 237,980; the published SE12 is 158,272.\[17\]
  - With an MA(1), Var3=3σ²+4γ1, which gives ρ1=−0.27.
  - Var12=12σ²+22γ1 gives ρ1=−0.30.
  - Total nonfarm gives ρ1=−0.27 from the 3-month SE.
  - A level error made of a random walk plus white noise (η_t=ξ_t+ζ_t−ζ_{t−1}, with Var ζ ≈ 0.6–0.7 Var ξ) reproduces both SEs.
- **Context.** The 12-month sampling SE, about 0.12% of private employment, is small next to the 0.4% (2024) and 0.6% (2025) benchmark revisions.\[10\]\[11\] Nonsampling error dominates the drift (this confirms H20 in that sense).
- **Remedy.** Add a ζ state, or use a design-based ARMA error as in Tiller 1992, with variances pinned to the BLS tables.\[52\]
- **Type.** Fix an error. Expected value high for the truth, cumulative and revision products, and modest for the one-month first print.
- **Confidence.** High on the arithmetic; medium on the MA(1) form, since BLS SEs are design-based and the basis of the 12-month SE was not documented in what I read.
- **Sources.** BLS CES All Employees SE tables (bls.gov/web/empsit/cesvarae.htm); Bell and Hillmer 1990; Pfeffermann and Tiller 2006.
- **Would overturn.** Documentation that the 3- and 12-month SEs are computed on a basis that cannot be compared with the 1-month SE.

**F3. One common η with unit loading cannot represent nested late-respondent samples.**
- **Claim.** The model forces equal error covariances across print pairs and a negative correlation between successive revisions. That is an artefact of the parameterisation, not "the signature of the second print's error".
- **Locus.** (C1.6–C1.7); A1.4; prior re-centring; Q2–Q3.
- **Algebra.**
  - Under nesting, e^(0)=e^(2)+u^(1)+u^(0) and e^(1)=e^(2)+u^(1) with independent increments. Then Cov(e0,e1)=Var(e1) > Cov(e0,e2)=Cov(e1,e2)=Var(e2), and the revisions r01=−u0 and r12=−u1 are uncorrelated.
  - The model instead gives Cov(e^v,e^w)=σ_η² for every pair and Cov(r01,r12)=−σ_1².
- **Empirical content.** The second-preliminary sampling variance of total nonfarm is 68% of the first, from (61,326/74,335)².\[17\]
- **Further caveat.** Late respondents are not random (nonresponse error, per Decker 2026), so the increments have means and may correlate with truth ("news").\[51\]
- **Remedy.** Use an increment (news-noise) form with rank-specific increment variances, scaled by the collection-rate gaps and anchored to the BLS SEs (Jacobs and van Norden 2011; Kishor and Koenig 2012). The description lists this only as a fallback.
- **Type.** Fix an error, plus adopt a better method. Expected value high.
- **Confidence.** High on the algebra; medium on the magnitudes.
- **Would overturn.** A within-release triangle, after F1 is fixed, that shows equal cross-print covariances and a significantly negative Cov(r01,r12).

**F4. Variance-inflation masking adds spurious log-determinant terms.**
- **Claim.** A masked entry with variance K·ω·σ_j² (K=10^6) contributes −½log(2πKωσ_j²)−v²/(2Kωσ_j²) to the log-likelihood. Its derivative with respect to log σ_j is −1+O(1/K), so every masked observation multiplies the prior on σ_j by σ_j^(−1).
- **Locus.** C5 Step 1; A5.4.
- **Algebra.**
  - The pins are masked in at least 11 of 12 months. Over a 35-year sample that is roughly 385 masked entries against 35 pins, so σ_pin is pushed toward zero whatever its LogNormal prior says.
  - The same pull acts on σ_q from the trailing 6–11 months of QCEW, on σ_1 and σ_2 at the frontier, and on any ω attached to masked entries.
- **Remedy.** Exact exclusion, which is standard: Durbin and Koopman 2012†; univariate treatment in Koopman and Durbin 2000† (doi:10.1111/1467-9892.00186). The description's alternative (c) should be the default.
- **Type.** Fix an error. Expected value high under the adopted reading, and effort trivial.
- **Confidence.** High; rests on algebra.
- **Would overturn.** K multiplying a parameter-free constant, which leaves only a negligible gain leak.

**F5. The "honest truth interval" criterion is inverted.**
- **Claim.** Before the release, Var(y_c^(0)|D)=λ_0²Var(g_c|D)+σ_η²+σ_0²ω exceeds Var(g_c|D) when λ_0≈1. A correct model therefore gives a truth interval narrower than the first-print interval, and the stated test rejects it.
- **Locus.** 5.1 evaluation; the 5.2 honest-interval condition; H2.
- **Replacement criteria.**
  - (i) Before the release, the gap Var(y^(0)|D)−λ_0²Var(g|D) should equal the sampling-plus-print floor σ_η²+σ_0².
  - (ii) After the print, Var(g_c|D,y_c^(0)) ≥ [1/Var(g_c|D)+λ_0²/(σ_η²+σ_0²)]^(−1). Truth must not collapse onto the print.
  - (iii) Check the coverage of truth intervals against QCEW-based realisations, with QCEW noise added, at a 6–12 month lag.
- **Type.** Fix an error. Expected value medium-high, because the test would reject correct models. Effort trivial.
- **Confidence.** High; rests on algebra.
- **Would overturn.** A reading of "truth" that includes sampling error, which would contradict C2.

**F6. Re-centring priors on the full revision history leaks the future and uses the data twice.**
- **Claim.** If the moments use months later than a backtest origin, X1 is broken. Even when they do not, the same triangle enters both the prior and the likelihood, which overstates certainty about the print parameters.
- **Further problem.** The moments are computed on cohort growth (F1) and interpreted through the common-η structure (F3).
- **Remedy.** Re-centre at each origin on vintage data available then, using a pre-sample disjoint from the estimation window. Alternatively, keep weakly informative priors and let the long triangle, which is already in the likelihood, do the work.
- **Type.** Fix an error. Expected value medium-high: it inflates backtest calibration at low effort.
- **Confidence.** High.
- **Would overturn.** Re-centring that is per-origin and on a pre-sample, which is not what the description says.

**F7. The adoption protocol cannot adjudicate at 24 origins, and GW is misapplied.**
- **Coverage.** At n=24 the binomial SE of empirical coverage is 10.2 points at 50%, 8.2 at 80% and 4.4 at 95%, so "no loss of coverage" cannot be measured.
- **Power.** For a paired test (5% level, 80% power) the minimum detectable standardised loss differential is 2.8/√24 = 0.57. Detecting 0.3 needs about 87 origins; detecting 0.2 needs about 196.
- **GW.** Giacomini and White 2006† (doi:10.1111/j.1468-0262.2006.00718.x) derive the test for limited-memory (rolling or fixed-window) estimators. Expanding snapshots fall outside it.
- **Consequence.** With the incumbent kept on non-rejection, 13 robustness checks and no multiplicity control, the protocol is in effect an incumbency rule.
- **Remedies.**
  - (1) Pseudo-real-time backtests on archived CES vintages: ALFRED PAYEMS vintages, and the Philadelphia Fed real-time data set (Croushore and Stark 2001), which includes payroll employment. These give hundreds of first-print origins. QCEW vintages are thinner.
  - (2) Fixed-smoothing DM tests for small samples (Coroneo and Iacone 2020, doi:10.1002/jae.2756), with Diebold 2015† (doi:10.1080/07350015.2014.983236) on comparing forecasts rather than models.\[41\]
  - (3) Leave-future-out CV or one-step predictive likelihood on the long history for structural choices (Bürkner, Gabry and Vehtari 2020†, doi:10.1080/00949655.2020.1783262).
  - (4) A model confidence set for the set of arms (Hansen, Lunde and Nason 2011†, doi:10.3982/ECTA5771), with Holm or Benjamini–Hochberg control for the gates.
  - (5) Interval and quantile scores in place of three coverage equalities.
  - (6) Stacking where arms are complementary (Yao, Vehtari, Simpson and Gelman 2018†, doi:10.1214/17-BA1091).
- **Type.** Fix an error, plus adopt a better method. Expected value high, because the protocol decides every other choice.
- **Confidence.** High.

**F8. The QCEW channel misreads QCEW reporting and revision.**
- **(a) Noise pattern.** BLS research finds third-month QCEW the most reliable. Changes across the quarter seam are larger and less often zero than changes within the quarter, and some employers report the same count in every month of a quarter (BLS 2016 ICES paper "How hard is it to count?"; MLR 2017 quarterly benchmarking).\[46\]\[55\]
  - So the relevant split is seam growth versus within-quarter growth, not middle versus boundary month.
  - Within-quarter growth is attenuated (loading below 1) and the seam carries the catch-up, which gives negative covariance between adjacent errors.
  - The coherent fix is to observe QCEW levels, with reporting error constant within the quarter, or third-month quarter-on-quarter growth.
- **(b) Vintage bias.** First-vintage QCEW is revised upward in BLS's examples: +0.04 to +0.10% for 2019 quarters, and +0.09 to +0.52% for 2022.\[32\]\[56\] Preliminary-to-final benchmarks moved +220k (2024, NSA) and +49k (2025, NSA). The tier therefore needs a bias, not only a noise multiplier, or the anchor sits too low in exactly the newest quarters.
- **(c) Seasonality.** BLS research (2011, ec110010) finds that three-fourths of CES–QCEW differences in monthly growth come from reporting, concentrated around November–January.\[57\] A scalar c_q is not enough. Give QCEW its own seasonal deviations, at least a seam term, which has period 3 and loads on the k=4 harmonic.
- **(d) Agency judgment.** The taxi and limousine exclusion shows the benchmark can depart from QCEW plus noncovered by agency judgment.\[4\]\[58\]
- **Type.** Fix an error. Expected value high, since every CES bias is measured relative to QCEW.
- **Confidence.** High on (a) and (b) as documented; medium on the sizes.
- **Would overturn.** Aggregate QCEW growth showing no seam pattern once seasonally adjusted.

**F9. SA prints plus an NSA channel double count, and the internal seasonal is incoherent with a concurrent X-13 target.**
- **Algebra.** For print v, the SA growth minus the NSA growth equals Δlog f_t^(v) exactly, where f is the concurrent X-13 factor. Given f, the NSA value adds no sample information. Independent ε^(v) and ε^n therefore double count the survey, and the resulting intervals are overconfident.
- **Why the seasonal cannot match.**
  - Concurrent factors are filters of NSA data that include month t, so they absorb part of a current surprise. Wright 2013 (doi:10.1353/eca.2013.0017) shows payroll seasonal factors absorbing cyclical movements.\[59\]
  - A six-harmonic annual-step seasonal cannot reproduce X-13 factors or BLS's 4- versus 5-week interval controls; March always has a 4-week interval.\[60\]\[61\]
  - The mismatch is month-patterned and common to all prints, so it loads on η and ε.
- **Remedy.**
  - Default C1 should use the SA prints with no internal seasonal.
  - NSA belongs only in an arm that replicates BLS's published X-13 specification files to map NSA draws into the SA first print.
  - QCEW, which is NSA, keeps its own seasonal (F8).
- **Type.** Adopt a better method, partly fixing an error. Expected value medium-high.
- **Confidence.** Medium-high.

**F10. Several prior scales are off by an order of magnitude or depend on units.**
- **σ̄_g (median 0.013).** The stationary SD of 1.3% a month is about 1.75 million private jobs. Outside 2020–21, month-to-month dispersion is around 0.05–0.1%, so the prior is 10–20 times too wide (my reading; not recomputed in this pass). It binds in the stochastic-volatility and drifting-mean arms and after masked spans. Centre near log 0.0015.
- **β ~ N(0, 0.3²) "as supplied".** This depends on units: with claims in thousands it implies absurd effects. Standardise covariates in real time and use an SD near 0.0005 per covariate SD.
- **Leaf loadings.** Centring at 1 with a unit-variance factor implies leaf growth SD near 1, i.e. 100% a month. Rescale to about 0.002. The idiosyncratic median of 0.006 also looks several times too large.
- **σ_q,mid.** A log-sd of 0.15 is near-dogmatic on a parameter assigned to the wrong months (F8).
- **σ_sea in C4.** HalfNormal(30k) is far looser than plausible residual seasonality.
- **Type.** Fix an error. Expected value medium.
- **Confidence.** High on units and loadings; medium on the empirical comparators.

**F11. The birth-death split is unidentified, and the 2026 change alters error propagation rather than just the level.**
- **Facts.** No channel separates g^c from b. Published BD contributions are known inputs at the first print and, since January 2026, frozen across the three prints (BLS cesbd).\[2\]\[7\]
- **Remedy.** Use one latent total growth, measured by QCEW. Treat CES as a continuing-sample link plus the published BD as a known offset. Covariates enter the CES bias, not a latent b.
- **Refinement of H19.** Because the BD forecast now uses current sample growth, first-closing sampling error is amplified and not undone at later prints.\[1\]\[62\]\[63\] The post-2026 era should therefore move σ_0 and the error structure, not only α_0. Frozen BD does not itself revise.
- **Scale.** BD error was −117k of the −862k NSA 2025 revision. Decker 2026 attributes most of the 2024–25 error to response and nonresponse.\[7\]\[51\]
- **BED.** BED can be used as a lagged covariate, but it is a function of QCEW.\[64\]
- **Type.** Adopt a better method. Expected value medium.
- **Confidence.** High on the facts. Medium on the amplification mechanism, since BLS publishes inputs, not coefficients.

**F12. The preliminary pin carries almost no information on ψ, the δ_pre prior has the wrong basis and sign, and ψ is immaterial.**
- **Algebra.** BLS's documented preliminary formula (state release) is (previous-year March noncovered + current March QCEW) − current March CES.\[65\]
  - With noncovered held at last year's level, the preliminary benchmark's 12-month growth minus QCEW growth is about −s_N·g_QCEW ≈ −0.03×0.01 = −0.0003. That holds whatever ψ is.
  - Preliminary-to-final differences reflect QCEW vintage revisions and the noncovered update.
  - "The preliminary overstated the downward revision" describes CES minus benchmark, not ψ. Taken in pin space, it would imply a negative δ_pre, not +0.0007.
- **X8.** X8 is false: given the QCEW March level, the pins are deterministic up to noncovered employment.
- **Size of ψ.** With s_N≈0.03 and a plausible noncovered-minus-covered growth gap of 1–2% a year, ψ is about 2.5–5×10⁻⁵ a month. That is at most a tenth of σ_η and at most a tenth of the 2024–25 benchmark drift.
- **Remedy.** Drop stage two or make ψ a known input, and compute the benchmark-drift product from C1's CES-versus-QCEW biases.
- **Type.** Fix an error. Expected value medium; it removes a channel confounded with α_2 (A2.6).
- **Confidence.** High. The national preliminary formula is assumed analogous to the verified state formula.

**F13. A density pool with a point consensus is undefined.**
- **Claim.** The CRPS of a point forecast is its absolute error, and a linear pool needs a density.
- **Options.**
  - (i) Dress the consensus with its historical error distribution, then pool.
  - (ii) Entropic tilting toward the consensus mean (Krüger, Clark and Ravazzolo 2017†).
  - (iii) Use the consensus as a known input, a noisy signal of y^(0), in the bias equation.
  - (iv) Kuang 2026, to carry the consensus point through to later-print densities.\[36\]
- **Caveat.** Consensus archives may require a paid licence.
- **Type.** Fix an error as specified, or extend scope if used as an input. Expected value medium-high for the headline.
- **Confidence.** High.

**F14. The government wedge model ignores persistence, and the release rule halts unnecessarily.**
- **Persistence.** First-print government changes persist. Examples are state and local hiring trends and federal episodes such as October 2025, when BLS's first print showed federal employment down 162,000 as some workers who had accepted a deferred-resignation offer came off federal payrolls. Wells Fargo's preview had expected roughly −125k.
- **I(2) objection.** It does not follow. A stationary AR(1) around μ_W, or a tightly drifting mean, keeps levels I(1).
- **Q17 rule.** Define the wedge within the release that first publishes month t, whatever its date. The 16 December 2025 release carried first prints for October and November and the revised September level in one vintage, so both wedges are exact.\[22\]\[23\]\[66\]
- **Residual seasonality.** If CES SA aggregates are sums of SA components (my understanding; to confirm), the wedge equals SA government by identity. Residual seasonality is then testable on the long history, and the monthly effects should be shrunk hard.
- **Type.** Adopt a better method; fix an error for Q17. Expected value medium-low.
- **Confidence.** Medium.

**F15. Transitory shocks, strikes and the pandemic are mishandled.**
- **Mechanism.** A transitory level shock is a non-invertible MA(1) in growth. An AR(1) with φ≈0.9 propagates it with the wrong sign afterwards.
- **Remedy.**
  - Add a level irregular, so growth carries ε_t−ε_{t−1}.
  - Add interventions with known timing from the BLS strike report, which is published before the release, and hurricane flags.
  - Use fat-tailed state innovations (Antolín-Díaz et al. 2024).\[48\]
  - Treat the pandemic span with state-variance scaling (Lenza and Primiceri 2022†) rather than masks alone.
- **Type.** Adopt a better method. Expected value medium; strike and storm months carry the largest first-print errors.
- **Confidence.** Medium-high.

**F16. Era boundaries are fixed with hindsight.**
- **Claim.** The 2022–25 and January 2026 eras, and the pre/post-pandemic means, are known at every origin under X2. The January 2026 birth-death break was announced in advance (BLS notice, November 2025), so it is admissible only from then on.\[5\]\[26\]\[67\]
- **Remedy.** Make the random-walk bias (C1.17) and a drifting mean (Antolín-Díaz et al. 2017) the defaults, with announced method changes entered as dated interventions.
- **Type.** Fix an error. Expected value medium.
- **Confidence.** High.

**F17. In the industry leg, the national channel double counts and leaf location is unidentified.**
- **Double count.** The national print's sampling error is the share-weighted sum of the leaf errors, because the respondents are the same. (C3.5) has no η and (C3.6) does, so the national print is treated as independent information and aggregate intervals come out too narrow.
- **How the literature handles it.** Pfeffermann and Tiller 2006 benchmark aggregates whose measurement errors are correlated, with a modified filter.\[41\] The fix here is to drop national prints when leaves are observed, or to make the national error a deterministic aggregate of jointly modelled leaf errors.
- **Location.** Free intercepts in both the CES (α^n_o) and QCEW (ϖ_o) channels leave leaf location identified only by priors.
- **Consistency.** BD treatment must match F11.
- **Expected gain.** Disaggregation gains for the aggregate first print should be small (Hendry and Hubrich 2011†, JBES).
- **Type.** Fix an error. Expected value medium.
- **Confidence.** High on the double count.

**F18. The diagnostics gate is weaker than it looks.**
- **Gate gaps.**
  - Starting chains near prior medians weakens R-hat. Use dispersed starts (Vehtari, Gelman, Simpson, Carpenter and Bürkner 2021†, doi:10.1214/20-BA1221).
  - There is no tail-ESS requirement even though the 10th/90th percentiles and 95% intervals are published.
  - Diagnostics should be run on the published functionals.
  - The three-level coverage check should be replaced by simulation-based calibration with data-dependent test quantities (Talts et al. 2018†, arXiv:1804.06788; Modrák et al. 2025, doi:10.1214/23-BA1404).\[68\]\[69\]
- **Computation.**
  - Sampling thousands of ω with NUTS invites funnel geometry.
  - The conjugate scheme in (C5.4) is a valid ordered blocked Gibbs: θ|ω,y with x marginalised, then x|θ,ω,y by simulation smoother, then ω|x,θ,y.
  - ν should be updated with ω integrated out (H21).
- **Type.** Fix an error and adopt a better method. Expected value medium-low for the headline, high for reliability.
- **Confidence.** High.

**F19. ρ_pw from 24 out-of-sample pairs is noise, and matters little.**
- **Precision.** SE(ρ̂)≈(1−ρ²)/√24≈0.2.
- **Effect on width.** With illustrative σ_private=90k and σ_wedge=25k, the total SD is 93.4k at ρ=0, 100.4k at ρ=0.3 and 86.0k at ρ=−0.3, a change of about ±8%. The materiality threshold is decided by noise.
- **Remedy.** Estimate dependence from long-history one-step errors, or fit a bivariate first-print model, and handle regime events with interventions.
- **Type.** Adopt a better method. Expected value low.
- **Confidence.** High.

**F20. The >150k splice flag misclassifies benchmark months.**
- **Evidence.** In BLS's 2025 benchmark Table 1, revisions to monthly changes were −159k (January 2025), −60k (February), −53k (March) and −50k (April).\[4\] The rule flags only January.
- **Remedy.** Use vintage benchmark metadata.
- **Type.** Fix an error. Expected value low-medium, at trivial effort.
- **Confidence.** High.

**F21. The degrees-of-freedom priors are inconsistent.**
- **Claim.** In C1, 2+Exp(0.1) has mean 12 and excludes ν≤2. C3's Gamma(2,0.1) has mean 20 and puts 1.75% mass below 2, where the variance is infinite. Unify them, and sample ν marginal of ω (F18).
- **Type.** Fix an error. Expected value low.
- **Confidence.** High.

**F22. Extend scope: free, public, real-time covariates.**
- **Candidates.** Weekly UI claims for the reference week, the BLS strike report, the ADP NER headline, Chicago Fed labor-market indicators, Indeed postings, the consensus where licensed, and JOLTS lagged one month to respect its ragged edge (H11).
- **Rule.** All enter only as covariates or known inputs, with real-time vintages.
- **Type.** Extend scope. Expected value medium.
- **Confidence.** Medium.

**F23. Extend scope: per-print totals and government revisions.**
- **Claim.** Government revisions are material: the March 2026 preliminary implied +99k.\[13\] Second- and third-print totals need per-print wedge targets.
- **Type.** Extend scope. Expected value low-medium.

## Part 3. Improvements ranked by expected value

| Rank | Finding | Type | P(real) | Effect on headline / revisions / truth | Effort | Why here |
|---|---|---|---|---|---|---|
| 1 | F1 within-release growth | fix an error | ~1.0 | large / large / medium | moderate | certain mechanism; contaminates every print parameter |
| 2 | F4 exact missing-data handling | fix an error | high (given reading) | small / medium / large | trivial | free to fix; distorts σ_pin, σ_q |
| 3 | F5 correct truth-interval test | fix an error | ~1.0 | gate logic | trivial | otherwise rejects correct models |
| 4 | F3 nested or increment error | fix an error / better method | high | medium / large / medium | moderate | revision products depend on it |
| 5 | F2 autocorrelated η | fix an error | high | small / medium / large | moderate | 12-month variance overstated ×2.26 |
| 6 | F7 archived-vintage evaluation, fixed-b DM, MCS | fix + better method | ~1.0 | decides adoption | moderate | 24 origins detect only effects ≥0.57 SD |
| 7 | F6 per-origin re-centring | fix an error | high | medium (backtest honesty) | low | look-ahead |
| 8 | F8 QCEW levels, seam, tier bias | fix an error | high | small / medium / large | moderate | anchor of all biases |
| 9 | F13 consensus via tilting or as signal | fix / extend | ~1.0 | large on headline | low-moderate | consensus embeds information outside the model |
| 10 | F9 drop NSA in C1; no internal seasonal | better method | high | medium / medium / small | low | removes double counting |
| 11 | F10 prior rescaling | fix an error | ~1.0 | medium | low | units bug in β; leaf loadings |
| 12 | F11 BD as known offset; 2026 error era | better method | high | medium | low | removes unidentified split |
| 13 | F16 drifting bias and mean | fix an error | high | medium | low | hindsight eras |
| 14 | F15 transitory irregular, strikes | better method | medium-high | medium in shock months | moderate | wrong-sign propagation |
| 15 | F12 drop or hard-code ψ | fix an error | ~1.0 | small | low (simplifies) | channel mis-specified, effect tiny |
| 16 | F17 C3 national channel | fix an error | high | medium (C3 only) | moderate | double count |
| 17 | F18 gate and Gibbs | fix / better method | high | small | low | reliability |
| 18 | F14 wedge persistence, Q17 rule | better method / fix | medium | small | low | wedge variance small |
| 19 | F20, F21, F19 | fix / better method | high | small | trivial | housekeeping |
| 20 | F22, F23 | extend scope | — | medium | moderate | after fixes |

Ranks 1–8 change what the backtest measures. Running any arm comparison before them would compare models with the same mis-specified observation layer.

## Part 4. Direct answers to the open questions

**Q1.** Collapse the split. Within two sources no channel separates g^c from b. Use one latent total growth, with the published BD contribution as a known CES offset (F11). Confidence: high.

**Q2.** Yes in population, but weakly, and only through QCEW. With unit QCEW loading, Cov(y^v,q)=λ_vV and Cov(y^v,y^w)=λ_vλ_wV+σ_η² give six moments for five unknowns. However, QCEW's seam distortion (F8) biases the λ estimates. An increment (news-noise) form is better identified, because revisions are observed exactly (F3). Confidence: medium-high.

**Q3.** Replace η with nested errors: rank-specific increment variances scaled by the collection-rate gaps and anchored to the BLS first- and second-preliminary SEs (variance ratio 0.68).\[17\] Equal loading forces equal cross-print covariances and a spurious negative revision correlation, which mis-calibrates revision intervals and the sign-change probabilities (F3). Confidence: high on direction, medium on size.

**Q4.** Yes, it is material. BLS SEs imply ρ1≈−0.27 to −0.30 (F2). The effect is modest for the one-month print, larger for the announced change once c−1's print is known, and large for 3- and 12-month and truth products. Confidence: high.

**Q5.** Not adequate. SA minus NSA is exactly the change in the official factor, so the two channels double count. Drop NSA from C1 (F9). Confidence: medium-high.

**Q6.** Model the pins as deterministic given QCEW plus noncovered, which drops X8, and give QCEW tier biases and seam structure (F8, F12). BD inputs enter as known offsets. Unit loading with no bias is defensible only for final-vintage, third-month levels. Confidence: high.

**Q7.** Use a level-space measurement of cumulated latent growth from the last benchmark level, with reporting error constant within the quarter. It adds information beyond growth only because it removes seam noise that summed growths retain. Preferably, replace the monthly growth channel with it. Confidence: medium.

**Q8.**
- QCEW should load total growth including births and deaths, as C1 does. C3 is inconsistent.
- Put leaf means in the latent process.
- Fix the scope terms ϖ_o (known small values or zero), because free terms in both the QCEW and CES channels leave leaf location identified only by priors (F17).
Confidence: high.

**Q9.** Not coherent as specified. Either target SA with no internal seasonal (recommended default), or forecast NSA and replicate BLS's X-13 specifications, including the 4- versus 5-week controls (F9). Confidence: medium-high.

**Q10.** Use an announced era break, admissible from November 2025, applied to the first-print bias and the error variances, with the published BD as a known offset.\[67\] A stochastic BD state is not identified (F11). Confidence: medium-high.

**Q11.**
- Revisions are predictable (Neumark and Wascher 1991; Aruoba 2008†; Haltom et al. 2005), which supports a slowly drifting bias over fixed eras.\[49\]\[50\]
- Evidence on collection rates is mixed. David Wilcox (PIIE RealTime Economics, October 2025) concluded that the idea that first-to-second revisions grew because first-estimate collection rates fell "seems to be incorrect".
- Collection rates are not revised, so their retrospective history is effectively real-time. As published series they exist only since December 2024, and the October 2025 value is missing.\[20\]
Confidence: medium.

**Q12.** Not worth carrying. ψ is about 2.5–5×10⁻⁵ a month, and the preliminary pin carries almost no information on it (F12). Loading 12 is adequate at that size. Use NSA pins only: SA and NSA revisions differ by seasonal re-estimation (−898k versus −862k in 2025).\[4\] Confidence: high.

**Q13.** Not sound: it double counts (F17). Expect little gain for the aggregate first print from disaggregation (Hendry and Hubrich 2011†). Confidence: high on the double count, medium on the gain.

**Q14.** Probably not: goods and services cycles and the 2020–21 reopening suggest two factors. With unit factor variance, centre the loadings near the SD of aggregate monthly growth (about 0.001–0.002) and use half-normal scale priors à la Gelman 2006† (F10). Confidence: medium.

**Q15.**
- Leaf results will be highly sensitive to static versus evolving seasonals; seasonals do drift (Wright 2013).\[59\]
- They will be moderately sensitive to the frontier.
- They will be highly sensitive to hyperpriors when a group has two to four children.
- The aggregate is less sensitive if national information is handled correctly.
Confidence: medium.

**Q16.** Unproven. Test on the long first-print history, and shrink with σ_sea at about 5k. Interventions already absorbed by BLS adjustment should enter through their announced change-space shape only if they are visible in the NSA data; otherwise leave them out (F14). Confidence: medium.

**Q17.** Define the wedge within the first-publishing release, whatever its date. Combined releases give exact wedges for both months (F14).\[22\] Confidence: high.

**Q18.** One correlation is adequate in effect (about ±8% on width). Estimate it from the long history and treat regime events as interventions. A joint model is not needed (F19). Confidence: high.

**Q19.**
- Yes: (C5.4) is valid in the stated order, and it is preferable to NUTS over the ω.
- Update ν marginal of ω.
- Laplace or INLA is not adequate for outlier allocation under Student-t errors, because the t log-likelihood is not log-concave (F18).
Confidence: medium-high.

**Q20.** Use absolute tolerances on the posterior scale, for example |bias| ≤ 0.1 posterior SD for central functionals and the 10th/90th percentiles, plus decision-scale limits such as 2k jobs on the headline median. The microcanonical literature reports bias as squared error normalised by posterior variance (Robnik, De Luca, Silverstein and Seljak 2023†, JMLR 24(311); the exact target was not re-checked). Confidence: medium.

**Q21.**
- The design can win on revision and truth calibration and on interval quality. It is unlikely to beat the consensus point forecast without consensus-type inputs (F13).
- Detecting a standardised loss difference of 0.3 needs about 87 origins, and 0.2 needs about 196. Use archived vintages (F7).
Confidence: high.

**Q22.** Yes: an MCS for arm sets, a Holm or BH correction for gates, and predictive-likelihood or leave-future-out comparisons on long histories. Weighted likelihood-ratio tests are optional (F7). Confidence: high.

**Q23.** Estimate total error variance as the variance of print-minus-QCEW-anchored growth over the long history. The nonsampling part is the residual after subtracting the published sampling variance. The 12-month sampling SE, about 0.12%, against 0.4–0.6% benchmark revisions shows that nonsampling error dominates at long horizons (F2). Confidence: medium-high.

**Q24.** Almost certainly not intended: the scale is 10–20 times the dispersion outside 2020–21. Recentre (F10). Confidence: high.

## Part 5. Findings register

| # | Claim (short) | Locus | Type | Severity | Confidence / basis |
|---|---|---|---|---|---|
| F1 | Cohort growth ≠ CES chained changes | 2.2, C1.7, C1.14 | fix an error | high | high / algebra + BLS |
| F2 | η autocorrelated, ρ1≈−0.27…−0.30 | C1.6, A1.5 | fix an error | high | high / BLS SE tables |
| F3 | Common η cannot nest prints | C1.6–7, A1.4 | fix / better method | high | high / algebra |
| F4 | Masking adds −log σ per entry | C5 Step 1 | fix an error | high | high / algebra (reading) |
| F5 | Truth-interval test inverted | 5.1, 5.2 | fix an error | medium-high | high / algebra |
| F6 | Re-centring leaks the future | 5.1 priors | fix an error | medium-high | high |
| F7 | n=24 protocol underpowered; GW misused | 5.6 | fix + better method | high | high / literature |
| F8 | QCEW seam, tier bias, own seasonal | C1.10–12 | fix an error | high | high / BLS research |
| F9 | SA+NSA double count; seasonal incoherent | C1.4, C1.9, X9 | better method | medium-high | medium-high |
| F10 | Prior scales and units | 5.1, 5.3, 5.4 | fix an error | medium | high/medium |
| F11 | BD split unidentified; 2026 mechanism | C1.2, C1.8 | better method | medium | high / BLS |
| F12 | Prelim pin ≠ ψ; ψ immaterial | C2.2–2.3, X8 | fix an error | medium | high / algebra + BLS |
| F13 | Pool with point consensus undefined | 5.6 | fix / extend | medium-high | high |
| F14 | Wedge persistence; release rule | C4, X3 | better method / fix | medium-low | medium |
| F15 | Transitory shocks, strikes | C1.1 | better method | medium | medium-high |
| F16 | Hindsight eras | C1.8, X2 | fix an error | medium | high |
| F17 | C3 national double count; location | C3.5–3.7 | fix an error | medium | high |
| F18 | MCMC gate; Gibbs order; ν | C5 | fix / better method | medium-low | high |
| F19 | ρ_pw noise, small effect | 2.5 | better method | low | high |
| F20 | Splice flag misfires | 5.6 | fix an error | low-medium | high / BLS |
| F21 | df priors inconsistent | C1.11, C3 | fix an error | low | high |
| F22 | Public real-time covariates | z_t, h_t | extend scope | medium | medium |
| F23 | Per-print totals, government revisions | 2.7 | extend scope | low-medium | medium |

## Caveats
- **† references.** These were not re-checked against publisher pages in this pass. Verify their DOIs before the final document.
- **Decker 2026 (NBER w34924).** Beyond the findings used above, it reports that average absolute revisions in 2020–2025 were more than double those in 2015–2019 (0.065 versus 0.028 percent of employment), and that in 2025 seasonal factors accounted for less than 10 percent of overall revisions.
- **National preliminary-benchmark formula.** Inferred from the verified state formula.
- **Quantities I derived.** The MA(1) fit, the variance inflation in F1, the ρ_pw widths and the empirical growth-dispersion comparators are my own calculations from published figures or my reasoning. Check them against data.
- **Masking reading.** F4 depends on the reading of the masking rule.
- **Forward-looking items.** The October 2025 federal decline is now a BLS figure (first print −162,000). Other market-preview statements cited here are expectations, not BLS findings.

## Sources

1. [When the First Number Isn't the Final Story - Trendency](https://trendency.com/economic/when-the-first-number-isnt-the-final-story/)
2. [Department of Labor Logo United States Department of Labor](https://www.bls.gov/web/empsit/cesbd.htm)
3. [Market Minute: The upcoming benchmark revisions to jobs data](https://realeconomy.rsmus.com/market-minute-the-upcoming-benchmark-revisions-to-jobs-data/)
4. [Department of Labor Logo United States Department of Labor](https://www.bls.gov/web/empsit/cesbmart.htm)
5. [Upcoming Changes to the Establishment Survey Birth-Death Model : U.S. Bureau of Labor Statistics](https://www.bls.gov/sae/notices/2025/upcoming-changes-to-the-establishment-survey-birth-death-model.htm)
6. [The Employment Situation - December 2025](https://www.bls.gov/news.release/archives/empsit_01092026.pdf)
7. [Page 1 of 23 Back to Top CES National Benchmark Article (HTML)](https://www.bls.gov/web/empsit/cesbmart.pdf)
8. [Breaking: US Nonfarm Payrolls benchmark revision shows 911,000 decrease for March 2025](https://www.fxstreet.com/amp/news/will-nonfarm-payrolls-revisions-hint-at-a-50-bps-fed-cut-next-week-202509081244)
9. [Revise the Messenger - COSM@AEI.org](https://cosm.aei.org/revise-the-messenger/)
10. [ces benchmark revision 2024](https://www.bls.gov/ces/publications/benchmark/ces-benchmark-revision-2024.pdf)
11. [THREE ONTHURSDAY FIRST TRUST ECONOMICS September 11, 2025](https://www.ftportfolios.com/Commentary/EconomicResearch/2025/9/11/bls-payroll-revisions-slash-job-gains-by-nearly-a-million)
12. [Current Employment Statistics - CES (National) : U.S. Bureau of Labor Statistics](https://www.bls.gov/ces/)
13. [CES Benchmark Revision 2026: Private Jobs Overstated 178k](https://jilliandoesbranding.substack.com/p/ces-benchmark-revision-2026-private-sector)
14. [BLS preliminary benchmark puts March 2026 payrolls 79,000 below the CES estimate · Fons Primus](https://fonsprimus.com/stories/bls-ces-preliminary-benchmark-march-2026/)
15. [Employment Situation Technical Note - 2026 M11 Results](https://www.bls.gov/news.release/empsit.tn.htm)
16. [The Employment Situation - November 2026](https://www.bls.gov/news.release/pdf/empsit.pdf)
17. [All Employees Standard Error Tables](https://www.bls.gov/web/empsit/cesvarae.htm)
18. [Current Employment](https://www.congress.gov/crs_external_products/IF/HTML/IF13084.html)
19. [Establishment surveys repricing/collection unit response rates at first closing : U.S. Bureau of Labor Statistics](https://www.bls.gov/osmr/response-rates/establishment-survey-repricing-collection-response-rates-at-first-preliminary-release.htm)
20. [Bls](https://download.bls.gov/pub/time.series/ce/ce.txt)
21. [The Employment Situation - November 2025](https://www.bls.gov/news.release/archives/empsit_12162025.pdf)
22. [BLS Statement on the Federal Government Shutdown](https://kystats.ky.gov/Content/Reports/BLS%20Statement%20on%20the%20Federal%20Government%20Shutdown%20November%202025.pdf?v=20260108014548)
23. [1 U.S. Payrolls Preview: Delayed Nov’25 Report](https://media.marketnews.com/USNFP_Nov2025_Preview_postshutdown_392dffc2d3.pdf)
24. [Department of Labor Logo United States Department of Labor](https://www.bls.gov/news.release/archives/empsit_12162025.htm)
25. [Department of Labor Logo United States Department of Labor](https://www.bls.gov/bls/2025-lapse-revised-release-dates.htm)
26. [empsit 11202025](https://www.bls.gov/news.release/archives/empsit_11202025.pdf)
27. [Presentation : U.S. Bureau of Labor Statistics](https://www.bls.gov/opub/hom/cew/archive/20241114/presentation.htm)
28. [Early Benchmark Revisions of State Payroll Employment](https://www.philadelphiafed.org/surveys-and-data/regional-economic-analysis/early-benchmark-revisions)
29. [What new data lead to the sometimes large revisions in wages and salaries?](https://www.bea.gov/help/faq/325)
30. [Presentation : U.S. Bureau of Labor Statistics](https://blsmon1.bls.gov/opub/hom/cew/presentation.htm)
31. [An official website of the United States government](https://www.bls.gov/cew/revisions/)
32. [Design : U.S. Bureau of Labor Statistics](https://www.bls.gov/opub/hom/cew/archive/20250909/design.htm)
33. [U.S. Bureau of Labor Statistics](https://bls.gov/web/empsit/cesseasadj.htm)
34. [CES State and Area Benchmark Article](https://www.bls.gov/web/laus/benchmark.htm)
35. [Technical Notes for the Current Employment Statistics Survey](https://blsmon1.bls.gov/web/empsit/cestn.htm)
36. alphaXiv
37. [Uncertain Kingdom: Nowcasting GDP and its Revisions](https://ideas.repec.org/p/cfm/wpaper/1824.html)
38. [Uncertain Kingdom: nowcasting GDP and its revisions](https://www.bankofengland.co.uk/working-paper/2018/uncertain-kingdom-nowcasting-gdp-and-its-revisions)
39. [On the Impact of Sampling Error on Modeling Seasonal Time Series](https://www.bls.gov/osmr/research-papers/2009/pdf/st090230.pdf)
40. [Modeling survey time series data with flow-observed CARMA ...](https://www2.census.gov/library/working-papers/2023/adrm/RRS2023-08.pdf)
41. OpenAlex
42. [Simon van Norden](https://svannorden.org/)
43. [Aggregate Output Measurements: A Common Trend Approach](https://emerald.com/insight/content/doi/10.1108/S0731-90532023000045B001/full/html)
44. [1 JULY/AUGUST 1993 FEDERAL RESERVE BANK OF DALLAS I N S I D E](https://www.dallasfed.org/-/media/Documents/research/swe/1993/swe9304a.pdf)
45. [Seasonal Adjustment of State and Metro CES Jobs Data](https://www.dallasfed.org/-/media/documents/research/papers/2015/wp1505.pdf)
46. [A quarterly benchmarking procedure for the Current Employment Statistics program : Monthly Labor Review : U.S. Bureau of Labor Statistics](https://blsmon1.bls.gov/opub/mlr/2017/article/a-quarterly-benchmarking-procedure-for-the-current-employment-statistics-program.htm)
47. [Juan Antolin-Diaz](https://mitsloan.mit.edu/faculty/directory/juan-antolin-diaz)
48. [wrap.warwick.ac.uk](https://wrap.warwick.ac.uk/181581)
49. [(PDF) Solving the mystery of the disappearing January blip in state employment data](https://www.researchgate.net/publication/5029915_Solving_the_mystery_of_the_disappearing_January_blip_in_state_employment_data)
50. [The efficiency of the benchmark revisions to the current employment statistics (CES) data](https://www.researchgate.net/publication/254408726_The_efficiency_of_the_benchmark_revisions_to_the_current_employment_statistics_CES_data)
51. [Author(s): Ryan Nunn Published: August 24, 2026](https://budgetlab.yale.edu/sites/default/files/page_to_pdf/1594/publication_1594.pdf)
52. [Technical Paper 63, Design and Methodology](https://www2.census.gov/programs-surveys/cps/methodology/tp63.pdf)
53. [How hard is it to count? Reconciling monthly survey and](https://www.bls.gov/osmr/research-papers/2016/pdf/st160060.pdf)
54. [PPT - Sources of Error in Survey and Administrative Data: The Importance of Reporting Procedures PowerPoint Presentation - ID:806010](https://www.slideserve.com/joaquin/sources-of-error-in-survey-and-administrative-data-the-importance-of-reporting-procedures)
55. [How hard is it to count? Reconciling monthly survey and administrative data:](https://ww2.amstat.org/meetings/ices/2016/proceedings/092_ices15Final00107.pdf)
56. [Design : U.S. Bureau of Labor Statistics](https://www.bls.gov/opub/hom/cew/archive/20220907/design.htm)
57. [www.bls.gov](https://www.bls.gov/osmr/research-papers/2011/pdf/ec110010.pdf)
58. [Revisions in State Establishment-based Employment Estimates Effective January 2026](https://www.bls.gov/web/laus/benchmark.pdf)
59. [Project MUSE - Unseasonal Seasonals?](https://muse.jhu.edu/article/543819)
60. [Seasonal Adjustment : U.S. Bureau of Labor Statistics](https://www.bls.gov/sae/seasonal-adjustment/)
61. [www.bls.gov](https://www.bls.gov/osmr/research-papers/1996/pdf/st960190.pdf)
62. [United States Employment: Office using employment](https://www.economy.com/united-states/employment-office-using-employment)
63. [CES Birth-Death Model Frequently Asked Questions](https://www.bls.gov/web/empsit/cesbdqa.htm)
64. [Future Revisions to Employment Growth](https://macromostly.substack.com/p/future-revisions-to-employment-growth)
65. [Department of Labor Logo United States Department of Labor](https://www.bls.gov/news.release/presae.htm)
66. [An official website of the United States government](https://www.bls.gov/news.release/archives/laus_12112025.htm)
67. [United States Employment: Service-providing](https://www.economy.com/united-states/employment-service-providing)
68. [Simulation-Based Calibration Checking for Bayesian Computation: The Choice of Test Quantities Shapes Sensitivity](https://projecteuclid.org/journals/bayesian-analysis/advance-publication/Simulation-Based-Calibration-Checking-for-Bayesian-Computation--The-Choice/10.1214/23-BA1404.full)
69. [\[PDF\] Simulation-Based Calibration Checking for Bayesian Computation: The Choice of Test Quantities Shapes Sensitivity](https://www.semanticscholar.org/paper/Simulation-Based-Calibration-Checking-for-Bayesian-Modr'ak-Moon/ef0d2250f48cf38592d11469cd10bab84aefb03e)
