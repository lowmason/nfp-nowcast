# Latent-employment nonfarm payroll nowcast methodology

> For agentic workers: when specs/latent-employment-nowcast-critique.md exists beside this
> file, REQUIRED SKILL: describe-critique-methodology (synthesize mode) —
> do not draft a spec directly.

This is a system-level description in math and prose, decoupled from any implementation. The system produces a real-time probabilistic nowcast of the first-published monthly change in U.S. total nonfarm payroll employment. It also produces coherent distributions for the later prints of the same month, for the revisions between prints, and for latent employment growth. Latent employment is measured by two sources only: the Current Employment Statistics survey (CES) and the Quarterly Census of Employment and Wages (QCEW). Every other series enters as a covariate or a known input and never as a measurement of the latent state.

Two labels are used throughout. **Default** is the specified configuration. **Alternative** is a registered arm that is compared with the default under the protocol of §5.6 and is otherwise not part of the system. The description states the specified design. It reports no results.

## 1. Component inventory

| Component (by methodological role) | Estimand / output | Consumes |
|---|---|---|
| C1. Aggregate private-sector state-space leg | Joint predictive distribution of the first, second and third CES prints of total-private growth for the target month; the revisions between prints; latent growth in the universe covered by unemployment insurance | CES total-private growth by print (SA) and NSA; QCEW private growth with revision tier and position in the quarter; birth-death and first-print-bias covariates; calendar and era indices |
| C2. Benchmark-informed truth layer | Latent growth in the CES universe (latent growth plus a scope wedge); expected benchmark drift | The states of C1; final and preliminary annual benchmark pins |
| C3. Industry-disaggregated private leg | Joint predictive distribution for every active industry leaf and every rollup above it, including total private; an alternative source of the private predictive used in composition | CES and QCEW growth by industry node; national CES prints; lagged published industry levels; published CES sampling errors by industry; industry birth-death inputs |
| C4. Government wedge leg | Predictive distribution of the wedge between the first-print changes of total nonfarm and total private employment | Same-release first-print changes of total nonfarm and total private; dated government interventions with announcement-based priors; calendar |
| C5. Posterior computation | Draws from the joint posterior of static parameters, mixture scales and latent paths for C1 to C4 | The models and snapshots of C1 to C4 |
| C6. Real-time evaluation and adoption protocol | Scores, calibration diagnostics and keep / simplify / remove verdicts for every arm | As-of snapshots at each forecast origin; realized prints by vintage; the consensus survey median; baseline forecasts |

## 2. Composition

### 2.1 Organizing identity

For reference month $t$,

$$
\Delta E_{t}^{00} = \Delta E_{t}^{05} + W_{t}, \qquad W_{t} \equiv \Delta E_{t}^{00} - \Delta E_{t}^{05}.
$$

Both changes are the ones announced in the release that first publishes month $t$: the first-print level of $t$ minus the level of $t-1$ as revised in that same release. The wedge is defined by subtraction within one release, so private plus wedge reproduces the published total by identity, publication rounding included. Economically the wedge is government employment. It is modeled as a difference, and not from the government series, so that no additivity residual can enter the headline.

### 2.2 Private change from growth draws

C1 (or C3) supplies joint draws of print-level growth. For draw $r$ and target month $c$,

$$
\Delta E_{c}^{05,(r)} = E_{c-1}^{(0)}\exp\big(y_{c}^{(0,r)}\big) - E_{c-2}^{(1)}\exp\big(y_{c-1}^{(1,r)}\big).
$$

Both base levels are published in the release before the target release. The two growth terms are drawn jointly, so their shared dependence on the latent path and on the CES sample error is kept. When month $c-1$ already has a first print, its sample error is informed by data and is not drawn from the prior. In the release that carries the annual benchmark, the comparison level for $c-1$ is the benchmark-revised one and the pairing of base levels switches accordingly.

### 2.3 Industry variant

When C3 supplies the private leg, the print draws come from its national print channels (equation C3.6). Every node $n$ at or above the frontier also gets latent changes by exact aggregation in level space within each draw:

$$
\Delta E_{n,t}^{(r)} = \sum_{\ell\in\mathcal{L}(n)} E_{\ell,t-1}\Big[\exp\big(g_{\ell,t}^{(r)}\big)-1\Big],
\qquad
g_{n,t}^{(r)} = \log\Big[\sum_{\ell\in\mathcal{L}(n)} w_{\ell\mid n,t-1}\exp\big(g_{\ell,t}^{(r)}\big)\Big].
$$

Summing within a draw carries the cross-leaf posterior covariance into every rollup. No reconciliation step follows.

### 2.4 Wedge draws

C4 supplies $W_{c}^{(r)}$, drawn with observation noise, so that both legs are posterior predictive quantities before they are added.

### 2.5 Dependence and summation

The two legs are fitted separately. Their out-of-sample forecast errors on the common backtest give an estimate of the error correlation $\rho_{pw}$. If the estimate is stable and materially positive, private and wedge draws are paired through a Gaussian copula with correlation $\rho_{pw}$, which is a rank-preserving reordering of one set of draws against the other. If its magnitude is below a pre-registered materiality threshold, the draws are paired independently. Draw counts are equalized by resampling the private draws with replacement to the wedge count. Then

$$
\Delta E_{c}^{00,(r)} = \Delta E_{c}^{05,(r)} + W_{c}^{(r)}.
$$

$\rho_{pw}$ is re-estimated whenever the private marginal changes.

### 2.6 Reported summaries

Point and interval estimates for every target are taken from the draw distribution of changes. Exponentiating a cumulated posterior-mean log-growth path is not used as a point estimate, because the mean of an exponential is not the exponential of the mean.

### 2.7 Scope of the total

There is one forecast of the total and it is built bottom-up, so point coherence holds by construction. Only first-print totals are produced. Later-print totals would need per-print wedge targets, which are not specified.

## 3. Cross-component assumptions

- **X1. Common knowability boundary.** For origin $\tau$ every component is fitted to the same snapshot $\mathcal{D}_{\tau}$. The snapshot holds only what was knowable at $\tau$: print availability by rank, QCEW publication and revision tier, benchmark flags and pins, industry levels and shares, covariates, published sampling errors, announced interventions. All censoring happens before a model sees data. If any input leaks from after $\tau$, backtest accuracy and calibration are overstated for every component.
- **X2. Fixed structure across origins.** State dimensions, parameter sets, eras, covariate sets, the industry frontier and the set of channels are the same at every origin. Only values and masks vary. If structure changes between origins, scores are not comparable across the backtest and the verdicts of §5.6 lose their meaning.
- **X3. Same-release wedge.** $W_{t}$ uses total and private changes from one release, checked by equality of release dates. If a release is delayed or combined with another, the check halts the wedge for the affected months, which are then masked. The system has no rule for building a wedge across releases.
- **X4. Units and timing.** C1 and C3 work in monthly log growth of same-rank published levels. C4 works in thousands of jobs. Conversion uses the as-of-correct base levels of §2.2. A wrong base level shifts the private change and breaks the identity with the published total.
- **X5. Separately fitted legs.** The private leg and C4 share no parameters and no latent states. Dependence between their errors is restored only through the single correlation $\rho_{pw}$. If the dependence varies by regime, or is not well described by a Gaussian copula, total intervals are miscalibrated even when both marginals are calibrated.
- **X6. Additivity of published aggregates.** Published total, private and government figures add up within two thousand each month. Published industry children sum to their parents within rounding. A systematic violation of the first blocks C4. A material violation of the second in a branch blocks the no-residual rollup of C3 for that branch until a residual measurement is added.
- **X7. Shared eras and masks.** Era boundaries are fixed in advance and shared by the components that use them. Months masked for the pandemic or for a missing release keep their calendar position in every component. A misplaced boundary biases stationary means and the first-print bias near turning points.
- **X8. The truth layer rests on the aggregate anchor.** C2 inherits the location and scale of latent growth from the QCEW channel of C1. It treats the annual pins as independent of the QCEW observations given the states. The benchmark is itself built mainly from QCEW, so this independence is approximate. If it fails, truth intervals are too narrow.
- **X9. Seasonal-adjustment concept.** SA channels and SA targets embed the statistical agency's concurrent seasonal adjustment. The model's own seasonal component applies to NSA channels only. If the two seasonal concepts diverge, SA and NSA channels disagree systematically and the disagreement is absorbed by print biases and noise scales.
- **X10. Print concept in composition.** The private first-print predictive is the only private input to the total. Second prints, third prints and truth are evaluated for the private leg alone.

## 4. Notation

Growth rates are monthly log differences, so 0.001 is 0.1 percent a month. Changes are in thousands of jobs. $\mathcal{N}(m, s^{2})$ is normal with mean $m$ and standard deviation $s$. $\mathrm{LogNormal}(a, s)$ has a normal logarithm with mean $a$ and standard deviation $s$. $\mathrm{TruncNormal}(m, s; l)$ is $\mathcal{N}(m, s^{2})$ truncated below at $l$. $\mathrm{HalfNormal}(s)$ is the absolute value of $\mathcal{N}(0, s^{2})$. $\mathrm{InvGamma}(a, b)$ has shape $a$ and scale $b$. $\mathrm{Gamma}(a, q)$ has shape $a$ and rate $q$. $\mathrm{Exp}(q)$ has rate $q$. A superscript $(r)$ marks posterior draw $r$. $\mathbb{1}\lbrace\cdot\rbrace$ is an indicator, a superscript $\top$ is a transpose, and $p(\cdot)$ is a probability density.

**Indices, data and published quantities**

| Symbol | Meaning | Domain / units |
|---|---|---|
| $t$ | reference month | $1,\dots,T$ |
| $m(t)$ | calendar month of $t$ | $1,\dots,12$; 1 is January |
| $j(t)$ | year index of $t$ | $1,2,\dots$ |
| $e(t)$, $e_{0}(t)$ | era of month $t$ for the growth mean; era for the first-print bias | integer |
| $\tau$ | forecast origin (as-of date) | date |
| $c$ | target month of a nowcast | month |
| $v$ | CES print rank: 0 first, 1 second, 2 third (the final sample-based estimate) | $\lbrace 0,1,2\rbrace$ |
| $r$ | posterior draw index | integer |
| $\mathcal{D}_{\tau}$ | snapshot of everything knowable at $\tau$ | — |
| $E_{t}^{(v)}$ | published SA level of total private employment for month $t$ at print $v$ | thousands |
| $y_{t}^{(v)}$ | cohort growth at print $v$: $\log E_{t}^{(v)} - \log E_{t-1}^{(v)}$ | log points |
| $y_{t}^{\mathrm{n}}$ | CES NSA growth of total private employment, from the latest admissible print | log points |
| $y_{t}^{\mathrm{q}}$ | QCEW growth of private employment, NSA | log points |
| $\Delta E_{t}^{00}$, $\Delta E_{t}^{05}$ | announced first-print change of total nonfarm and of total private employment | thousands |
| $W_{t}$ | government wedge | thousands |
| $z_{t}$ | covariates of the birth-death term | as supplied |
| $h_{t}$ | covariates of the first-print bias | as supplied |

**Aggregate leg (C1)**

| Symbol | Meaning | Domain / units |
|---|---|---|
| $g_{t}^{\mathrm{c}}$ | growth of continuing units | log points |
| $b_{t}$ | net birth-death contribution to growth | log points |
| $g_{t}$ | latent SA growth, $g_{t}^{\mathrm{c}} + b_{t}$, in the universe covered by unemployment insurance | log points |
| $s_{t}$ | seasonal component of NSA growth | log points |
| $A_{k,t}$, $B_{k,t}$ | cosine and sine amplitudes of harmonic $k$ | log points |
| $K$ | number of harmonics | 6 |
| $\eta_{t}$ | CES sample error common to all CES measurements of month $t$ | log points |
| $\phi$, $\phi_{\mathrm{raw}}$ | persistence of continuing-units growth, and its value before the cap at 0.99 | $(0, 0.99]$ |
| $\mu_{e}$ | stationary mean of continuing-units growth in era $e$ | log points |
| $\sigma_{g,t}$, $\sigma_{g}$, $\bar{\sigma}_{g}$ | innovation scale of continuing-units growth (time-varying, constant, and the implied stationary standard deviation) | log points |
| $\sigma_{S,k}$ | step scale of the amplitudes of harmonic $k$ | log points |
| $\beta_{0}$, $\beta$ | intercept and covariate coefficients of the birth-death term | — |
| $\phi_{b}$, $\sigma_{b}$ | persistence and innovation scale of the stochastic birth-death alternative | — |
| $\alpha_{v}$, $\lambda_{v}$, $\sigma_{v}$ | bias, loading and noise scale of print $v$; $\alpha_{0}$ varies with $t$ | — |
| $\bar{\alpha}_{0}$, $a_{e}$ | base first-print bias and its deviation in era $e$ | log points |
| $\gamma$, $\vartheta_{t}$, $\sigma_{\vartheta}$ | covariate coefficients, random-walk residual and its step scale in the first-print bias alternative | — |
| $\alpha_{\mathrm{n}}$, $\lambda_{\mathrm{n}}$, $\sigma_{\mathrm{n},v}$ | bias, loading and print-indexed noise scale of the NSA channel | — |
| $c_{\mathrm{q}}$ | amplitude of the seasonal in QCEW relative to CES NSA | positive |
| $\sigma_{\mathrm{q},t}$, $\sigma_{\mathrm{q,mid}}$, $\sigma_{\mathrm{q,bdy}}$ | QCEW noise scale and its two position-specific bases | log points |
| $\kappa_{t}$ | known multiplier for the revision tier of the QCEW observation of month $t$ | positive |
| $\sigma_{\eta}$ | scale of the common CES sample error | log points |
| $\epsilon_{j,t}$ | measurement error of channel $j$; written $\epsilon_{t}^{(v)}$, $\epsilon_{t}^{\mathrm{n}}$, $\epsilon_{t}^{\mathrm{q}}$ for the named channels | log points |
| $\omega_{j,t}$, $\nu_{j}$ | scale-mixture variable of that error and the degrees of freedom of channel family $j$ | positive |
| $\sigma_{j,t}$ | base noise scale of channel $j$ at $t$ | log points |
| $\chi_{t}$, $\mu_{\chi}$, $\rho_{\chi}$, $\sigma_{\chi}$ | log-volatility path of the growth innovation and its mean, persistence and step scale (alternative) | — |
| $\varepsilon^{\cdot}$ | independent standard normal innovation of the process named in the superscript | — |
| $\theta$ | vector of static parameters of a leg | — |

**Truth layer (C2)**

| Symbol | Meaning | Domain / units |
|---|---|---|
| $\psi_{t}$, $\sigma_{\psi}$ | scope wedge between the universe covered by unemployment insurance and the CES universe, and its step scale | log points |
| $M$ | a benchmark March | month |
| $y_{M}^{\mathrm{pin}}$, $\sigma_{\mathrm{pin}}$ | final benchmark pin and its noise scale | log points |
| $y_{t}^{\mathrm{pre}}$, $\sigma_{\mathrm{pre}}$, $\delta_{\mathrm{pre}}$ | preliminary benchmark pin, its noise scale and its bias | log points |

**Industry leg (C3)**

| Symbol | Meaning | Domain / units |
|---|---|---|
| $n$, $o$ | a hierarchy node; a node at which an observation is made | 28 nodes |
| $n_{0}$, $n_{\mathrm{eh}}$ | the national node, total private; the education and health supersector | — |
| $g_{n,t}$, $\Delta E_{n,t}$ | growth and change in level of node $n$, obtained by rollup | log points; thousands |
| $\mathcal{F}$, $L$ | active latent frontier and its number of leaves | $10 \le L \le 19$ |
| $\ell$ | a leaf of the frontier | — |
| $\mathcal{L}(n)$ | leaves of the frontier at or below node $n$ | — |
| $E_{\ell,t}$ | published level of leaf $\ell$, as of the origin | thousands |
| $w_{\ell\mid n,t}$ | share of leaf $\ell$ in node $n$: $E_{\ell,t}$ over the sum of $E_{i,t}$ for $i\in\mathcal{L}(n)$ | $(0,1)$ |
| $\bar{w}_{\ell}$ | fixed reference share used in the sign constraint | $(0,1)$ |
| $f_{t}$, $\phi_{f}$, $\zeta_{t}$ | common factor, its persistence and its unit-variance innovation | — |
| $g_{\ell,t}$, $\lambda_{\ell}$ | latent growth of leaf $\ell$ and its factor loading | log points |
| $u_{\ell,t}$, $\phi_{\ell}$, $\sigma_{u,\ell}$ | idiosyncratic component of leaf $\ell$, its persistence and innovation scale | log points |
| $s_{\ell,t}$, $A_{\ell,k}$, $B_{\ell,k}$ | seasonal of leaf $\ell$ and its static cosine and sine coefficients | log points |
| $b_{\ell,t}$ | birth-death input of leaf $\ell$, known | log points |
| $M_{o,\ell,t}$ | known weight of leaf $\ell$ in the observation at node $o$ | $[0,1]$ |
| $y_{o,t}^{\mathrm{n}}$, $y_{o,t}^{\mathrm{q}}$ | CES NSA growth and QCEW growth at node $o$ | log points |
| $\alpha_{o}^{\mathrm{n}}$, $\lambda_{o}^{\mathrm{n}}$ | bias and loading of the CES NSA channel at node $o$ | — |
| $c_{\mathrm{q},o}$, $\varpi_{o}$ | seasonal amplitude and scope term of the QCEW channel at node $o$ | — |
| $\mu_{\lambda}$, $\sigma_{\lambda}$ | hyper-mean and hyper-scale of the loadings | — |
| $d$ | dimension of the state vector | integer |

**Government wedge and assembly (C4, §2)**

| Symbol | Meaning | Domain / units |
|---|---|---|
| $\mu_{W}$ | constant drift of the wedge | thousands |
| $S_{m}$, $S_{m,j}$ | effect of calendar month $m$ (static; in year $j$ for the evolving alternative) | thousands |
| $\sigma_{\mathrm{sea}}$, $\sigma_{\mathrm{dr}}$ | scale of the monthly effects; scale of their annual drift | thousands |
| $x_{t}$, $\iota$ | row of known intervention shapes at $t$ and the vector of intervention sizes $\iota_{i}$ | thousands |
| $\bar{\iota}_{i}$, $\sigma_{\iota,i}$ | prior mean and standard deviation of intervention $i$, set from its announcement | thousands |
| $\sigma_{W}$, $\nu_{W}$ | noise scale of the wedge and degrees of freedom of its heavy-tailed alternative | — |
| $\epsilon_{t}^{W}$ | wedge error | thousands |
| $\rho_{pw}$ | correlation between private and wedge forecast errors | $(-1,1)$ |

**State-space form and computation (C5)**

| Symbol | Meaning | Domain / units |
|---|---|---|
| $x_{t}$, $x_{1:T}$ | state vector; the whole latent path | $\mathbb{R}^{d}$ |
| $F$, $Q_{t}$ | transition matrix and innovation covariance | — |
| $I$ | identity matrix | $d\times d$ |
| $H_{t}$, $R_{t}$ | observation matrix and observation-noise covariance | — |
| $\delta_{t}^{x}$, $\delta_{t}^{y}$ | offsets of the transition and observation equations, known given $\theta$ | — |
| $y_{t}$, $y$ | stacked observation vector at $t$; all unmasked observations of a leg | — |
| $m_{t\mid t-1}$, $P_{t\mid t-1}$ | predicted state mean and covariance | — |
| $m_{t\mid t}$, $P_{t\mid t}$ | filtered state mean and covariance | — |
| $e_{t}$, $V_{t}$, $G_{t}$ | innovation, its covariance, and the gain | — |
| $\omega$ | collection of all scale-mixture variables of a leg | — |
| $\hat{\epsilon}_{j,t}$ | residual of channel $j$ at $t$ given one draw of the states | — |
| $\varphi$, $\hat{\varphi}$, $z_{\varphi}$ | a published posterior functional, its Monte Carlo estimate, and the standardized difference between two samplers | — |

**Abbreviations**

| Symbol | Meaning | Domain / units |
|---|---|---|
| CES | Current Employment Statistics, the monthly establishment survey | — |
| QCEW | Quarterly Census of Employment and Wages | — |
| SA, NSA | seasonally adjusted; not seasonally adjusted | — |
| NUTS | No-U-Turn sampler, a dynamic Hamiltonian Monte Carlo algorithm | — |
| ESS, MCSE | effective sample size; Monte Carlo standard error | — |
| BFMI | Bayesian fraction of missing information | — |
| CRPS | continuous ranked probability score | — |
| PIT | probability integral transform | — |
| MZ | Mincer–Zarnowitz regression of actuals on forecasts | — |
| GW, DM, HLN | Giacomini–White test; Diebold–Mariano test; Harvey–Leybourne–Newbold small-sample correction | — |
| TOST | two one-sided tests of equivalence | — |

## 5. Per-component descriptions

### 5.1 C1 — Aggregate private-sector state-space leg

#### Notation

No additions to §4.

#### Problem formulation and data-generating story

**Observed.** At origin $\tau$ the snapshot holds, for total private employment:

- three full-history series of SA cohort growth $y_{t}^{(v)}$, $v = 0,1,2$, each with its own availability mask. At the frontier only the first print exists. One month back the first and second exist. From two months back all three exist. A month whose level in a given print was touched by an annual benchmark revision is masked in that print's series;
- NSA growth $y_{t}^{\mathrm{n}}$, taken for each month from the latest admissible print;
- QCEW growth $y_{t}^{\mathrm{q}}$ for every month of every published quarter, with its position in the quarter and its revision tier;
- covariates $z_{t}$ for the birth-death term (cyclical indicators: unemployment insurance claims and job openings and labor turnover measures, as monthly series) and $h_{t}$ for the first-print bias (first-closing collection rate, overall response rate, share of the estimate that comes from the birth-death model);
- calendar and era indices.

**Institutional facts the model relies on.**

1. CES publishes three sample-based estimates of each month, in three successive monthly releases. Each later estimate adds late respondents.
2. Published SA figures use concurrent seasonal adjustment: the factors are re-estimated at every release.
3. A CES estimate combines a sample-based link for continuing establishments with a model-based net birth-death contribution. That model changed with the January 2026 estimates, when current sample information began to inform its forecasts.
4. Once a year CES levels are benchmarked to a near-census count for March, built mainly from QCEW. The March revision is spread linearly over the preceding eleven months. Later months are recomputed from the new base with updated birth-death and seasonal inputs. A preliminary benchmark estimate is announced in late summer and the final one is published early in the following year.
5. QCEW is a quarterly census of jobs covered by unemployment insurance, about 97 percent of CES-scope employment. It reports a level for each month, is published several months after the quarter ends, and is revised in later quarterly releases. At any origin the newest QCEW month is roughly six to eleven months old.

**Latent process.** Continuing-units growth is a stationary first-order autoregression around an era-specific mean:

$$
g_{t}^{\mathrm{c}} = \phi g_{t-1}^{\mathrm{c}} + (1-\phi)\mu_{e(t)} + \sigma_{g,t}\varepsilon_{t}^{g}. \tag{C1.1}
$$

By default $\sigma_{g,t} = \sigma_{g} = \bar{\sigma}_{g}\sqrt{1-\phi^{2}}$, so $\bar{\sigma}_{g}$ is the stationary standard deviation, and the initial state is drawn from the stationary distribution. The net birth-death contribution is deterministic given parameters:

$$
b_{t} = \beta_{0} + z_{t}^{\top}\beta. \tag{C1.2}
$$

Latent SA growth is their sum:

$$
g_{t} = g_{t}^{\mathrm{c}} + b_{t}. \tag{C1.3}
$$

The seasonal component of NSA growth is a Fourier sum with $K = 6$ harmonics,

$$
s_{t} = \sum_{k=1}^{K}\Big[A_{k,t}\cos\Big(\frac{2\pi km(t)}{12}\Big) + B_{k,t}\sin\Big(\frac{2\pi km(t)}{12}\Big)\Big], \tag{C1.4}
$$

whose amplitudes are constant within a calendar year and take one Gaussian step each January:

$$
A_{k,t} = A_{k,t-1} + \mathbb{1}\lbrace m(t)=1\rbrace \sigma_{S,k}\varepsilon_{k,t}^{A},
\qquad
B_{k,t} = B_{k,t-1} + \mathbb{1}\lbrace m(t)=1\rbrace \sigma_{S,k}\varepsilon_{k,t}^{B}. \tag{C1.5}
$$

The sine term of the sixth harmonic is zero in every month, so the seasonal has eleven effective amplitudes. The CES sample error of month $t$ is white noise shared by every CES measurement of that month:

$$
\eta_{t}\sim\mathcal{N}(0,\sigma_{\eta}^{2}) \quad\text{independently over } t. \tag{C1.6}
$$

**Measurement.** Each CES print is its own measurement of latent growth. None is treated as truth:

$$
y_{t}^{(v)} = \alpha_{v}(t) + \lambda_{v}g_{t} + \eta_{t} + \epsilon_{t}^{(v)}, \qquad v\in\lbrace 0,1,2\rbrace. \tag{C1.7}
$$

$\alpha_{1}$ and $\alpha_{2}$ are constants. The first-print bias varies by era, with deviations partially pooled around a base:

$$
\alpha_{0}(t) = \bar{\alpha}_{0} + a_{e_{0}(t)}. \tag{C1.8}
$$

The proposed first-print-bias eras are before 2020, 2020 to 2021, 2022 to 2025, and from January 2026. The NSA channel has its own bias and loading and shares the sample error:

$$
y_{t}^{\mathrm{n}} = \alpha_{\mathrm{n}} + \lambda_{\mathrm{n}}\big(g_{t}^{\mathrm{c}} + s_{t} + b_{t}\big) + \eta_{t} + \epsilon_{t}^{\mathrm{n}}. \tag{C1.9}
$$

QCEW observes growth with a loading fixed at one, no bias, and no CES sample error. It shares the shape of the seasonal with CES NSA and scales its amplitude:

$$
y_{t}^{\mathrm{q}} = g_{t}^{\mathrm{c}} + c_{\mathrm{q}}s_{t} + b_{t} + \epsilon_{t}^{\mathrm{q}}. \tag{C1.10}
$$

Every measurement error is Student-t, written as a scale mixture of normals (Geweke 1993):

$$
\epsilon_{j,t}\mid\omega_{j,t}\sim\mathcal{N}\big(0, \omega_{j,t}\sigma_{j,t}^{2}\big),
\qquad
\omega_{j,t}\sim\mathrm{InvGamma}\big(\nu_{j}/2, \nu_{j}/2\big). \tag{C1.11}
$$

Degrees of freedom are pooled by channel family: one value for the CES channels and one for QCEW. The base scale is $\sigma_{v}$ for print $v$ and $\sigma_{\mathrm{n},v}$ for an NSA value that comes from a print of rank $v$. For QCEW it depends on the position of the month in its quarter and on the revision tier:

$$
\sigma_{\mathrm{q},t} = \kappa_{t}\sigma_{\mathrm{q,mid}}\quad\text{(middle month of a quarter)},
\qquad
\sigma_{\mathrm{q},t} = \kappa_{t}\sigma_{\mathrm{q,bdy}}\quad\text{(first or third month)}. \tag{C1.12}
$$

**Estimands.** For target month $c$ at origin $\tau$: the joint predictive distribution of $\big(y_{c}^{(0)}, y_{c}^{(1)}, y_{c}^{(2)}\big)$ given $\mathcal{D}_{\tau}$; the announced private change of §2.2; the revisions between prints; and the latent growth $g_{c}$, labeled as growth in the universe covered by unemployment insurance.

#### Estimation / inference procedure

**State-space form.** The state vector is $x_{t} = \big(g_{t}^{\mathrm{c}}, A_{1,t}, B_{1,t},\dots,A_{K,t}, B_{K,t}, \eta_{t}\big)$ plus any state added by an alternative. The transition is diagonal: $\phi$ for growth, one for the amplitudes, zero for the sample error. The innovation covariance is diagonal: $\sigma_{g,t}^{2}$; $\sigma_{S,k}^{2}$ in January and zero in other months; $\sigma_{\eta}^{2}$. The era mean, the birth-death term and the biases are offsets that are known given the parameters. The observation vector stacks the three prints, the NSA channel and the QCEW channel in a fixed order. Its noise covariance is diagonal with entries $\omega_{j,t}\sigma_{j,t}^{2}$. A missing observation keeps its position and is masked as described in §5.5.

**Likelihood.** Given $\theta$ and the mixture variables, the system is linear and Gaussian, and the marginal likelihood of all observations is computed exactly by the filter of §5.5. The mixture variables carry the priors of (C1.11), which makes each error Student-t once they are integrated out.

**Priors.**

| Parameter | Prior | Role |
|---|---|---|
| $\phi$ | $\phi = \min(\phi_{\mathrm{raw}}, 0.99)$ with $\phi_{\mathrm{raw}}\sim\mathrm{Beta}(18, 2)$ | persistence of continuing-units growth |
| $\bar{\sigma}_{g}$ | $\mathrm{LogNormal}(\log 0.013, 0.5)$ | stationary standard deviation of continuing-units growth |
| $\mu_{e}$ | $\mathcal{N}(0.001, 0.005^{2})$ for each era | stationary mean; two eras, before and after the pandemic |
| $\sigma_{S,k}$ | $\mathrm{LogNormal}(\log 0.0003 - \log k, 0.5)$ | seasonal step scale, shrinking with harmonic order |
| initial $A_{k}$, $B_{k}$ | $\mathcal{N}(0, 0.015^{2})$ | initial seasonal amplitudes |
| $\beta_{0}$ | $\mathcal{N}(0.001, 0.002^{2})$ | birth-death intercept |
| $\beta$ | $\mathcal{N}(0, 0.3^{2})$ for each covariate | birth-death covariate effects |
| $\bar{\alpha}_{0}$, $\alpha_{1}$, $\alpha_{2}$ | $\mathcal{N}(0, 0.003^{2})$ | print biases |
| $a_{e}$ | $\mathcal{N}(0, 0.002^{2})$, non-centered | era deviations of the first-print bias |
| $\lambda_{v}$ | $\mathrm{TruncNormal}(1, 0.1; 0.5)$ | print loadings |
| $\sigma_{v}$ | $\mathrm{LogNormal}(\log 0.002, 0.5)$ before re-centering | print-specific noise scale |
| $\sigma_{\eta}$ | $\mathrm{LogNormal}(\log 0.0005, 0.5)$ | common CES sample error, centered near the published sampling error of the monthly change in log units |
| $\alpha_{\mathrm{n}}$ | $\mathcal{N}(0, 0.005^{2})$ | NSA bias |
| $\lambda_{\mathrm{n}}$ | $\mathrm{TruncNormal}(1, 0.1; 0.5)$ | NSA loading, not tied to the SA loadings |
| $\sigma_{\mathrm{n},v}$ | $\mathrm{LogNormal}(\log 0.002, 0.5)$ | NSA noise scale by print rank |
| $\sigma_{\mathrm{q,mid}}$ | $\mathrm{LogNormal}(\log 0.0005, 0.15)$ | QCEW noise, middle month of a quarter |
| $\sigma_{\mathrm{q,bdy}}$ | $\mathrm{LogNormal}(\log 0.002, 0.5)$ | QCEW noise, first and third months |
| $c_{\mathrm{q}}$ | $\mathrm{LogNormal}(\log 0.93, 0.10)$, or fixed at a calibrated value | seasonal amplitude of QCEW relative to CES NSA |
| $\nu_{j}$ | $\nu_{j} = 2 + \mathrm{Exp}(0.1)$ | degrees of freedom by channel family |

**Identification.**

- Location and scale of $g_{t}$ come from the QCEW channel, the only channel with unit loading and no bias. The latent state therefore lives in QCEW space and every CES bias is measured relative to it.
- $\alpha_{0}$ is separated from $\mu_{e}$ by persistent gaps, within an era, between first prints and QCEW-anchored growth.
- $\sigma_{\eta}$ is separated from the $\sigma_{v}$ by the positive covariance of same-month errors across prints. This needs at least two CES observations of a month. At the frontier only the sum of the first-print and common variances is informed.
- $\lambda_{v}$ and $\sigma_{v}$ are weakly separated by three prints a month. The truncation and the near-unit priors carry weight.
- $g_{t}^{\mathrm{c}}$ and $b_{t}$ are not separated by any channel (see A1.9).

**Prior re-centering from the revision triangle.** Before the print system is scored, the priors of the print parameters are re-centered on moments of the full history of months that have more than one print, leaving out pandemic months and months touched by a benchmark splice. The mean first-to-second revision informs the difference of biases plus the difference of loadings times mean growth. The variance of that revision informs the sum of the two print variances. A negative correlation between the first-to-second and second-to-third revisions is the signature of the second print's error entering both. The covariance of same-month errors across prints informs $\sigma_{\eta}$.

**Predictive draws.** For each posterior draw,

$$
y_{c}^{(v,r)} = \alpha_{v}^{(r)}(c) + \lambda_{v}^{(r)}g_{c}^{(r)} + \eta_{c}^{(r)} + \epsilon_{c}^{(v,r)}, \tag{C1.13}
$$

with $\eta_{c}$ drawn from its prior when no CES observation of month $c$ exists and $\epsilon$ drawn from the Student-t mixture. Revisions follow directly, and the common sample error cancels in every same-month contrast:

$$
y_{c}^{(1,r)} - y_{c}^{(0,r)} = \alpha_{1}^{(r)} - \alpha_{0}^{(r)}(c) + \big(\lambda_{1}^{(r)}-\lambda_{0}^{(r)}\big)g_{c}^{(r)} + \epsilon_{c}^{(1,r)} - \epsilon_{c}^{(0,r)}. \tag{C1.14}
$$

Reported revision products are the expected first-to-second and second-to-third revisions, the probability that the sign of the print changes by the third print, the expected cumulative revision, and central intervals for each.

**Alternatives.**

- *Seasonal evolution.* A small amplitude step every month, in place of one step each January.
- *Stochastic birth-death.* A persistent state in place of (C1.2), with $\phi_{b}\sim\mathrm{Beta}(2,3)$ and $\sigma_{b}\sim\mathrm{LogNormal}(\log 0.003, 0.5)$:

$$
b_{t} = \phi_{b}b_{t-1} + (1-\phi_{b})\beta_{0} + z_{t}^{\top}\beta + \sigma_{b}\varepsilon_{t}^{b}. \tag{C1.15}
$$

- *Stochastic volatility of growth.* A log-volatility path sampled in non-centered form and not marginalized, with $\mu_{\chi}\sim\mathcal{N}(0,1)$, $\rho_{\chi}\sim\mathrm{Beta}(18,2)$ and $\sigma_{\chi}\sim\mathrm{LogNormal}(\log 0.1, 0.5)$:

$$
\sigma_{g,t} = \sigma_{g}\exp(\chi_{t}/2), \qquad \chi_{t} = \mu_{\chi} + \rho_{\chi}(\chi_{t-1}-\mu_{\chi}) + \sigma_{\chi}\varepsilon_{t}^{\chi}. \tag{C1.16}
$$

- *Richer first-print bias.* Covariates in the mean, and optionally in the first-print noise scale, plus a random-walk residual with $\sigma_{\vartheta}\sim\mathrm{LogNormal}(\log 0.0002, 0.7)$:

$$
\alpha_{0}(t) = \bar{\alpha}_{0} + a_{e_{0}(t)} + h_{t}^{\top}\gamma + \vartheta_{t}, \qquad \vartheta_{t} = \vartheta_{t-1} + \sigma_{\vartheta}\varepsilon_{t}^{\vartheta}. \tag{C1.17}
$$

- *Slowly drifting growth mean* in place of fixed eras, as a robustness arm for turning points.
- *Pooled prints.* The nested restriction of equal biases and loadings across prints with no common sample error.
- *Increment form.* The first print and the two revision increments observed with independent errors (in the manner of Kishor and Koenig 2012), held as a fallback if the common sample-error state causes sampling pathologies.
- *One CES transform.* The SA prints alone or the NSA channel alone.

#### Assumptions and limitations

- **A1.1 Conditional linearity.** Given static parameters and mixture variables, states and observations are jointly Gaussian and linear in log growth. If growth dynamics are nonlinear at turning points, predictive tails are wrong when they matter most.
- **A1.2 QCEW anchor.** QCEW loads on latent growth with coefficient one and no bias. If QCEW growth is biased relative to true employment growth, through scope changes, late-reported units or imputation, that bias moves into every CES bias and the truth label is wrong by the same amount.
- **A1.3 QCEW noise structure.** Position in the quarter and revision tier are assumed to capture all heteroskedasticity, with known tier multipliers. If quarter-boundary artifacts are systematic patterns and not noise, the seasonal and $c_{\mathrm{q}}$ absorb them, and $c_{\mathrm{q}}$ is weakly identified to begin with.
- **A1.4 Equal sample error across prints.** One $\eta_{t}$ loads with coefficient one on all three prints and on the NSA channel. Later prints include more respondents, so the true sample errors are highly correlated but not equal, and they shrink with rank. If the difference is material, revision densities are too tight.
- **A1.5 White-noise sample error.** $\eta_{t}$ is independent across months. The survey sample overlaps from month to month. If the sampling error of monthly changes is serially correlated, the dependence between adjacent prints is misstated, and so is the announced change, which combines two months.
- **A1.6 Constant print parameters.** $\alpha_{1}$, $\alpha_{2}$, the loadings and the noise scales are fixed over the sample, and $\alpha_{0}$ moves only by era. Falling response rates and the 2026 change to the birth-death model can move them within an era. If they do, the first-print bias is an average over regimes.
- **A1.7 Benchmark masking.** Benchmark-revised rows are removed from the print channels and benchmark information enters through QCEW (and through the pins of C2). Months after a benchmark March are first published from the new base, so some benchmark information still enters through unmasked first prints and may be counted twice around benchmark releases.
- **A1.8 Seasonal form.** The seasonal is a six-harmonic Fourier sum whose amplitudes step once a year. If the seasonal pattern shifts within a year, the NSA and QCEW channels are misfit until the next January, and the SA target moves through re-estimated official factors that the model cannot represent.
- **A1.9 Continuing units against birth-death.** Every channel loads the sum $g_{t}^{\mathrm{c}} + b_{t}$. No measurement separates the two. $\beta_{0}$ and $\mu_{e}$ are identified only in sum, through their priors, and the covariate effects $\beta$ act as regression effects on latent growth. If the split is read structurally, the reading rests on priors alone.
- **A1.10 Two transforms of one sample.** The SA prints and the NSA channel come from the same survey responses. Their dependence is carried only by $\eta_{t}$. If residual dependence remains, CES is over-weighted and intervals are too narrow.
- **A1.11 Independent heavy tails.** Errors are Student-t and independent across channels and months given the mixture variables. If several channels are hit in one month by a common cause, the filter treats one shock as several independent surprises.
- **A1.12 Fixed eras.** Era boundaries for the growth mean and the first-print bias are set in advance. A misplaced or missing boundary biases the mean near the break.
- **A1.13 Base levels of the announced change.** The announced change uses base levels from the previous release. If a release revises more history than the prior month, the pairing rule of §2.2 must switch, or the announced change is misstated by the size of the base revision.
- **A1.14 No measurement of the target month.** Until the first print is published no channel observes month $c$. The predictive for $c$ is a forecast from the latent dynamics, the covariates and the learned print biases. If these carry little signal about the month's news, the leg cannot improve on revision-aware time-series baselines in point accuracy, and its value lies in calibration and in revision forecasting.

#### Evaluation criteria

- First-print predictive: CRPS, central-interval coverage at 50, 80 and 95 percent, PIT, and the MZ regression, all under §5.6. The same battery applies to the second and third prints where actuals exist.
- Revision-forecast calibration: realized first-to-second and second-to-third revisions regressed on their predictive means over the full multi-print history. This long-history test is the primary evidence for the print system, because the print-level backtest is short.
- Consistency of news and noise: the split of revisions implied by the model, between latent news and print-specific noise, is compared with an empirical decomposition of the same revisions (Mankiw and Shapiro 1986; Aruoba 2008). Persistent disagreement triggers respecification of the print parameters.
- Nested restriction: the pooled-print alternative against the default. If they are indistinguishable, the pooled form is kept.
- No regression on the first print: the print system replaces a pooled incumbent only with parity or better on the first print and calibrated revision predictives.
- Honest truth interval: at the target month the interval for latent growth must be wider than the interval for the first print, since truth is confirmed only after a long delay. A truth interval as tight as the print interval is treated as an identification or implementation error.
- Prior against posterior: overlap is reported for $c_{\mathrm{q}}$, the print biases and loadings, and $\sigma_{\eta}$.
- Simulation: on data simulated from the model, posterior intervals for the latent path and for the print predictive attain nominal 50, 80 and 95 percent coverage.
- Sensitivity arms: removal of the SA or NSA transform; QCEW channel on and off; annual against monthly seasonal steps; deterministic against stochastic birth-death; an overlay of the implied seasonal factors on published ones.
- Forecastability ceilings are specific to the target. Print targets carry the survey's sampling-error floor for the relevant vintage. Truth has no sampling floor but a long information lag.

#### Open questions for the reviewer

Q1 to Q6, Q9 to Q11, Q21 and Q24 in §6.

### 5.2 C2 — Benchmark-informed truth layer

#### Notation

No additions to §4.

#### Problem formulation and data-generating story

The annual benchmark replaces the March CES level with a near-census count: QCEW plus employment outside unemployment insurance coverage. What the benchmark adds to the QCEW channel of C1 is therefore the difference in scope between the two universes. CES counts some categories that unemployment insurance does not cover, such as railroads and religious organizations, and leaves out some that it does. That difference is small and slow. It is modeled as a random walk, and truth in the CES universe is latent growth plus the wedge:

$$
\psi_{t} = \psi_{t-1} + \sigma_{\psi}\varepsilon_{t}^{\psi}, \qquad \text{CES-universe growth} = g_{t} + \psi_{t}. \tag{C2.1}
$$

**Observed.** The wedge is observed only through annual pins. The final pin at benchmark March $M$ is the 12-month growth to March implied by the benchmarked CES level minus the 12-month growth implied by QCEW:

$$
y_{M}^{\mathrm{pin}} = 12\psi_{M} + \epsilon_{M}^{\mathrm{pin}}, \qquad \epsilon_{M}^{\mathrm{pin}}\sim\mathcal{N}(0,\sigma_{\mathrm{pin}}^{2}). \tag{C2.2}
$$

The preliminary benchmark is announced about five months before the final one. It enters at its announcement month as an early, biased observation of the same quantity:

$$
y_{t}^{\mathrm{pre}} = 12\psi_{t} + \delta_{\mathrm{pre}} + \epsilon_{t}^{\mathrm{pre}}, \qquad \epsilon_{t}^{\mathrm{pre}}\sim\mathcal{N}(0,\sigma_{\mathrm{pre}}^{2}). \tag{C2.3}
$$

Both pins are masked in every month that is not a pin month and before they are published.

**Why pins and not monthly observations.** Monthly growth rates of the benchmarked series are not used as measurements. Inside a benchmark year they are a linear allocation of one March revision, which creates artificial serial dependence, and they repeat information the QCEW channel already supplies.

**Staging.** In the first stage the truth target is reported in QCEW space, as $g_{t}$, with no wedge and no pins. The second stage adds the wedge and the pins and reports CES-universe truth.

**Estimands.** The path of $g_{t} + \psi_{t}$ and its value at the target month, and the expected benchmark drift of month $c$, truth minus third print:

$$
\big(g_{c} + \psi_{c}\big) - y_{c}^{(2)} = (1-\lambda_{2})g_{c} - \alpha_{2} + \psi_{c} - \eta_{c} - \epsilon_{c}^{(2)}. \tag{C2.4}
$$

#### Estimation / inference procedure

The wedge is one more state of the C1 system, with transition coefficient one and innovation variance $\sigma_{\psi}^{2}$. The pins are two more observation channels with Gaussian errors and loading 12. Estimation is joint with C1 by the procedure of §5.5.

Priors: $\psi_{0}\sim\mathcal{N}(0, 0.0003^{2})$; $\sigma_{\psi}\sim\mathrm{LogNormal}(\log 2\times10^{-5}, 1)$; $\sigma_{\mathrm{pin}}\sim\mathrm{LogNormal}(\log 0.0003, 0.5)$; $\delta_{\mathrm{pre}}\sim\mathcal{N}(0.0007, 0.001^{2})$. The center of the last prior reflects the two most recent benchmark cycles, in which the preliminary estimate overstated the downward revision. It is wide because there are only two such pairs. No separate prior is specified for $\sigma_{\mathrm{pre}}$.

The loading of 12 treats the wedge as constant within the benchmark year. The approximation error is of order $66\sigma_{\psi}$ at most, which is negligible at the prior scale.

**Alternative.** An exact cumulator state for the 12-month sum in place of the loading-12 approximation, to be used only if the posterior of $\sigma_{\psi}$ is not small.

#### Assumptions and limitations

- **A2.1 Slow wedge.** The wedge is a random walk with a very small step. If scope differences move quickly, as after a coverage change, both the random walk and the loading-12 approximation fail.
- **A2.2 Few pins.** There is one final pin a year, so the wedge is weakly identified and its posterior stays close to its prior. If it is reported without overlap diagnostics, a prior is mistaken for an estimate.
- **A2.3 Pins independent of QCEW.** See X8.
- **A2.4 One basis for the pins.** The headline benchmark revision is published on an NSA basis, while revisions to the level series are SA. The pin must be built on one basis. If the two are mixed, the pin carries a seasonal artifact.
- **A2.5 Constant preliminary bias.** $\delta_{\mathrm{pre}}$ is a constant informed by two historical pairs. If the method behind the preliminary estimate changes, the prior is wrong and there is too little data to correct it.
- **A2.6 Third-print bias against wedge.** Monthly third prints against anchored growth identify $\alpha_{2}$. Annual pins identify the wedge. With few pins the two are partly confounded, and the confounding is resolved by the tight prior on $\sigma_{\psi}$.

#### Evaluation criteria

- Overlap of prior and posterior for the wedge path and for $\sigma_{\psi}$, reported at every fit.
- Pin residuals, final and preliminary.
- Out-of-sample calibration of the benchmark-drift product against realized benchmark revisions, on the months whose benchmark year has closed. That window is short and lagged.
- The honest-interval condition of §5.1 applied to CES-universe truth.

#### Open questions for the reviewer

Q6 and Q12 in §6.

### 5.3 C3 — Industry-disaggregated private leg

#### Notation

No additions to §4.

#### Problem formulation and data-generating story

**Taxonomy.** Private employment is arranged in a fixed hierarchy of 28 nodes: one national node, two domains (goods-producing and private service-providing), ten supersectors, and fifteen sectors under six of the supersectors. Manufacturing splits into durable and nondurable goods. Trade, transportation and utilities splits into four sectors. Financial activities, education and health services, and leisure and hospitality split into two each. Professional and business services splits into three. Mining and logging, construction, information and other services have no sector split.

**Active latent frontier.** Stochastic growth is modeled at a fixed set of nodes $\mathcal{F}$, the frontier, that satisfies four conditions. No frontier node is an ancestor or descendant of another. Every terminal branch is covered by exactly one frontier node. The frontier is the same for every origin, month and posterior draw. Every node above it is a deterministic rollup. The baseline frontier is the ten supersectors, $L = 10$. A refinement replaces a supersector by all of its sector children and never keeps both. Mixed frontiers are allowed: refining manufacturing and trade, transportation and utilities gives $L = 14$, and the fully refined frontier has $L = 19$. Missing observations change masks and never the frontier.

**Latent process.** A common factor carries the cycle shared by the leaves, and each leaf adds an idiosyncratic autoregression:

$$
f_{t} = \phi_{f}f_{t-1} + \zeta_{t},\quad \zeta_{t}\sim\mathcal{N}(0,1);
\qquad
g_{\ell,t} = \lambda_{\ell}f_{t} + u_{\ell,t};
\qquad
u_{\ell,t} = \phi_{\ell}u_{\ell,t-1} + \sigma_{u,\ell}\varepsilon_{\ell,t}^{u}. \tag{C3.1}
$$

The factor innovation variance is fixed at one and the loadings absorb scale. As written, the factor and the idiosyncratic components have mean zero, so the mean growth of a leaf must enter elsewhere. The design lists leaf means among the pooled parameters and gives the QCEW channel a free term, and it does not say which of the two carries the mean (see Q8). The sign of the factor is fixed by requiring a positive loading on the education and health branch, with fixed reference shares:

$$
\sum_{\ell\in\mathcal{L}(n_{\mathrm{eh}})}\bar{w}_{\ell}\lambda_{\ell} > 0, \tag{C3.2}
$$

where $n_{\mathrm{eh}}$ is the education and health supersector. The constraint is the same whether that supersector is a leaf or has been replaced by its two sectors.

**Seasonal and birth-death.** By default each leaf has a static Fourier seasonal with $K = 6$, a fixed function of the calendar month with eleven effective coefficients per leaf and no seasonal state:

$$
s_{\ell,t} = \sum_{k=1}^{K}\Big[A_{\ell,k}\cos\Big(\frac{2\pi km(t)}{12}\Big) + B_{\ell,k}\sin\Big(\frac{2\pi km(t)}{12}\Big)\Big]. \tag{C3.3}
$$

The leaf birth-death term $b_{\ell,t}$ is a known input with no state. It is built from the net birth-death figures published by industry and has a structural break at January 2026. By default it enters with no free parameter. A leaf-specific intensity on this input, pooled across the hierarchy, is an alternative.

**Rollups.** Reported growth and changes for every node come from the exact level-space aggregation of §2.3. Inside the filter, an observation at a node above the frontier loads the linear combination

$$
g_{n,t} \approx \sum_{\ell\in\mathcal{L}(n)} w_{\ell\mid n,t-1}g_{\ell,t}, \tag{C3.4}
$$

with lagged published shares treated as known constants. This keeps the system linear. The gap between the linear and the exact form is of order $10^{-6}$ log points.

**Measurement.** Every observation keeps its own node $o$ and is mapped to the frontier by a known weight $M_{o,\ell,t}$. If $o$ is a leaf, the weight selects that leaf. If $o$ is above the frontier, the weights are the lagged shares of its leaves. If $o$ is below a leaf, the observation cannot be represented at the current grain and is masked, unless it has first been rolled up to the leaf with a coherent variance. The CES NSA channel is the primary measurement at each selected node:

$$
y_{o,t}^{\mathrm{n}} = \alpha_{o}^{\mathrm{n}} + \lambda_{o}^{\mathrm{n}}\sum_{\ell\in\mathcal{F}} M_{o,\ell,t}\big(g_{\ell,t} + s_{\ell,t} + b_{\ell,t}\big) + \epsilon_{o,t}^{\mathrm{n}}. \tag{C3.5}
$$

CES observations enter at a non-overlapping set of nodes: no selected node is an ancestor or descendant of another. The SA series at the same node is masked by default, because it repeats the NSA sample information. Domain-level CES observations are masked by default when their children are observed. The national prints are the exception. They are kept because they define the headline target and have much tighter sampling error, and they take the form of (C1.7) with latent growth replaced by the mapped sum:

$$
y_{t}^{(v)} = \alpha_{v}(t) + \lambda_{v}\sum_{\ell\in\mathcal{F}} w_{\ell\mid n_{0},t-1}\big(g_{\ell,t} + b_{\ell,t}\big) + \eta_{t} + \epsilon_{t}^{(v)}. \tag{C3.6}
$$

QCEW at node $o$ has a loading fixed at one, a scaled seasonal, a scope term, and the tiered noise of (C1.12):

$$
y_{o,t}^{\mathrm{q}} = \sum_{\ell\in\mathcal{F}} M_{o,\ell,t}\big(g_{\ell,t} + c_{\mathrm{q},o}s_{\ell,t}\big) + \varpi_{o} + \epsilon_{o,t}^{\mathrm{q}}. \tag{C3.7}
$$

In addition, the newest QCEW level published at each origin acts as a tight anchor, with non-zero noise, at a leaf or an admissible node above the frontier. It is never a hard constraint, it uses the noise floor of its revision tier, and an unpublished quarter stays masked. The formal construction of this anchor is not specified beyond that (see Q7).

Errors follow (C1.11), with degrees of freedom shared by channel family across all leaves. The acute pandemic months of 2020 are masked industry by industry, because the shock differed greatly across industries.

**Estimands.** For every leaf: the predictive distribution of latent growth and of the level change at the target month. For every rollup: the same, by exact aggregation. For total private: the print predictives from (C3.6), which feed §2.2.

#### Estimation / inference procedure

**State dimension.** With static seasonals and known birth-death inputs the state holds the factor and one idiosyncratic component per leaf, so $d = 1 + L$ before the common sample-error state and any optional state. With stochastic seasonal amplitudes per leaf, $d = 1 + L(1 + 2K) = 1 + 13L$: 131 for ten leaves, 170 for thirteen, 248 for nineteen.

**Priors.** Parameters are partially pooled down the hierarchy: sectors within their supersector, supersectors within their domain, and domain-level hyperparameters at the national node. Nodes above the frontier are pooling groups even though they are deterministic rollups. Pooling applies to loadings, persistences, means, seasonal scales, observation-error multipliers and, where they are estimated, birth-death intensities. All hierarchical parameters are non-centered. Each group has few children, so hyperpriors are informative by design.

- Factor persistence: $\phi_{f}$ has the prior of $\phi$ in C1.
- Loadings: $\lambda_{\ell} = \mu_{\lambda} + \sigma_{\lambda}\varepsilon_{\ell}^{\lambda}$ within a group, with $\mu_{\lambda}\sim\mathcal{N}(1, 0.3^{2})$ and $\sigma_{\lambda}\sim\mathrm{HalfNormal}(0.3)$. These documented values are not on the scale of monthly log growth when the factor innovation has unit variance (see Q14).
- Idiosyncratic persistence is pooled on the logit scale. Idiosyncratic innovation scales are lognormal with a median near 0.006, adjusted by leaf, and log standard deviation 0.5.
- CES NSA channel: $\lambda_{o}^{\mathrm{n}}\sim\mathrm{TruncNormal}(1, 0.1; 0.5)$ and $\alpha_{o}^{\mathrm{n}}\sim\mathcal{N}(0, 0.005^{2})$. The noise scale is lognormal with log standard deviation 0.4, centered on the published sampling error of the node. Published standard errors of the one-month change are the intended calibration source. Relative standard errors of the level are used only as conservative upper bounds. The source and vintage of the calibration are part of the snapshot.
- QCEW channel: $c_{\mathrm{q},o}\sim\mathrm{LogNormal}(\log 0.93, 0.10)$ and the position and tier structure of C1.
- Degrees of freedom: $\mathrm{Gamma}(2, 0.1)$ for each channel family, shared across leaves. C1 uses a shifted exponential for the same role.

**Computation.** Three strategies are defined.

- *Exact joint marginalization (default).* All states are integrated out by one filter. Cost is reduced in two ways that leave the result exact: the prediction step is computed block by block, because the common and leaf blocks do not interact in the transition; and observations are processed one scalar at a time, which is valid when the observation noise is diagonal (Koopman and Durbin 2000).
- *Sampled factor path (fallback).* The factor's innovation path is sampled in non-centered form, and given that path the leaves are independent small systems that are filtered separately. This gives up marginalization of the factor in exchange for lower filtering cost.
- *Two-stage cut (rejected).* Feeding a factor posterior from the aggregate leg into separate leaf models is not a joint posterior and uses the aggregate observations twice.

The stochastic-seasonal alternative uses the annual-step amplitudes of (C1.5) for each leaf.

#### Assumptions and limitations

- **A3.1 Additive published hierarchy.** Published children sum to their published parents within rounding, in each vintage, so rollups need no residual term (X6). If a branch is not additive, its rollup is biased by the residual.
- **A3.2 Known shares.** Lagged published shares are constants. If levels are revised materially after the origin, in-filter maps and rollups use shares that later change. The effect is second order unless a benchmark moves levels.
- **A3.3 One common factor.** Co-movement across industries is one-dimensional. If goods and services cycles differ, the idiosyncratic terms absorb the second cycle as if it were independent across leaves, and aggregate intervals are too narrow.
- **A3.4 National prints reuse survey information.** The national prints are built from the same sample as the leaf observations and are entered as separate measurements tied only through $\eta_{t}$. If that reuse is material, the industry posterior is overconfident. The model is therefore run with and without the national channels.
- **A3.5 Leaf noise.** Sampling error is large in small industries, so their leaf nowcasts are noisy and may fail leaf-level calibration checks. This is expected and is not by itself a failure of the leg.
- **A3.6 Static seasonal.** A leaf seasonal cannot evolve from year to year in the default. If industry seasonal patterns drift, the misfit goes into the idiosyncratic component.
- **A3.7 Known birth-death input.** The leaf birth-death term is taken as known. It enters the CES channels and not the QCEW channel, which differs from C1 (see Q8). If the published figures are wrong at turning points, the error passes into the CES bias and noise.
- **A3.8 No print system at the leaf.** Leaf CES channels have no print-specific biases. Print predictives exist only for the national aggregate. Leaf outputs are latent growth, not forecasts of any particular print.
- **A3.9 Prior sensitivity.** Groups have two to four children, so hyper-scales are weakly identified and results depend on the informative hyperpriors.
- **A3.10 Fixed frontier.** The frontier cannot adapt to data availability. If a leaf's data deteriorate, the leaf is carried by the factor and the priors alone.

#### Evaluation criteria

- System gate for the ten-leaf model: the diagnostics gate of §5.5 holds over the whole backtest; cost per fit stays within a pre-registered multiple of the aggregate leg's (four in the current design); the assembled total-private first-print CRPS is no worse than the aggregate leg's with a keep verdict under §5.6; coverage at 50, 80 and 95 percent is not degraded; and the ablations of the QCEW anchor, of the national channels, and of the choice of CES observation nodes have been run and dispositioned.
- Each branch refinement is a separate, pre-registered comparison against the parent-leaf incumbent. A parent is replaced only if child coverage is sufficient across the backtest, parent and child data are coherent, assembled private CRPS and coverage pass the verdict rule, the branch's own MZ and PIT diagnostics are not grossly off, and cost and diagnostics stay within budget. Branches are ranked for refinement by coverage, precision, coherence and incremental information, and not by taxonomy. A mixed frontier is an acceptable end state.
- Leaf and rollup diagnostics (MZ, PIT, coverage) are reported for every node, with expectations set by each node's published sampling error. The primary gate stays the assembled headline.
- Simulation: recovery of the factor scale and sign constraints under both a supersector and a refined frontier, and coherence of leaf and rollup outputs.

#### Open questions for the reviewer

Q7, Q8 and Q13 to Q15 in §6.

### 5.4 C4 — Government wedge leg

#### Notation

No additions to §4.

#### Problem formulation and data-generating story

**Observed.** $W_{t}$ for every month in which total and private first prints come from one release. Three sets of months are masked and keep their calendar position: January 2020 to December 2021; any month without a regular release, which so far means October 2025, published together with November; and the target month.

**Model.** The wedge is modeled directly in thousands of jobs per month:

$$
W_{t} = \mu_{W} + S_{m(t)} + x_{t}^{\top}\iota + \epsilon_{t}^{W}, \qquad \epsilon_{t}^{W}\sim\mathcal{N}(0,\sigma_{W}^{2}). \tag{C4.1}
$$

- *Drift.* $\mu_{W}$ is a constant. A random-walk drift on the change would imply an integrated-of-order-two level and is not used.
- *Seasonal.* Eleven free monthly effects and a twelfth fixed by a sum-to-zero constraint, in non-centered form:

$$
S_{m} = \sigma_{\mathrm{sea}}\varepsilon_{m}^{S}\quad(m = 1,\dots,11), \qquad S_{12} = -\sum_{m=1}^{11} S_{m}. \tag{C4.2}
$$

Monthly effects are used, and not a Fourier sum, because the signal is a set of sharp changes tied to the school year.
- *Interventions.* $x_{t}$ holds pre-built shapes for dated government events and only their sizes $\iota_{i}$ are estimated. Shapes follow the announced mechanism in change space: a permanent reduction in force is a single pulse; a phased reduction is spread evenly over its months; decennial census hiring is a pulse followed by geometric givebacks; a shutdown with back pay nets to about zero and is handled by the mask. Each size has the prior $\mathcal{N}(\bar{\iota}_{i}, \sigma_{\iota,i}^{2})$ taken from the announcement, so a new shock is imposed from what was announced and is not inferred from one or two months of data. Only interventions announced by the origin are included.
- Federal, state and local government series are used for diagnostics and for calibrating intervention priors. They are never regressors in the likelihood, because that would duplicate the target.

**Estimand.** The predictive distribution of $W_{c}$ at the target month, observation noise included:

$$
W_{c}^{(r)} = \mu_{W}^{(r)} + S_{m(c)}^{(r)} + x_{c}^{\top}\iota^{(r)} + \sigma_{W}^{(r)}\varepsilon^{(r)}, \tag{C4.3}
$$

with $\varepsilon^{(r)}$ standard normal, or standard Student-t in the heavy-tailed alternative.

#### Estimation / inference procedure

Priors: $\mu_{W}\sim\mathcal{N}(0, 50^{2})$; $\sigma_{\mathrm{sea}}\sim\mathrm{HalfNormal}(30)$; $\sigma_{W}\sim\mathrm{HalfNormal}(30)$. The model has no latent path, so the sampler of §5.5 is applied to the parameters directly.

**Alternatives.** Both are off by default and are promoted only if a dedicated wedge backtest improves CRPS or interval calibration without a material loss of point accuracy.

- *Heavy tails.* Student-t errors with $\nu_{W} = 2 + \mathrm{Exp}(0.1)$, evaluated directly, to absorb strike, census and reduction-in-force outliers without inflating $\sigma_{W}$.
- *Evolving seasonal.* Each monthly effect follows a random walk over years around its base, and the sum-to-zero constraint is re-imposed every year:

$$
S_{m,j} = \sigma_{\mathrm{sea}}\varepsilon_{m}^{S} + \sigma_{\mathrm{dr}}\sum_{i=2}^{j}\varepsilon_{m,i}^{D}\quad(m\le 11), \qquad S_{12,j} = -\sum_{m=1}^{11} S_{m,j}, \tag{C4.4}
$$

with $\sigma_{\mathrm{dr}}\sim\mathrm{HalfNormal}(5)$, and with $S_{m(t),j(t)}$ replacing $S_{m(t)}$ in (C4.1).

#### Assumptions and limitations

- **A4.1 Independent errors.** Wedge errors are independent across months. If government hiring shocks persist, intervals for consecutive months are too narrow.
- **A4.2 Known shapes.** Intervention shapes and timing are fixed from announcements. If the realized timing differs, the error falls on the noise term in the months that matter most.
- **A4.3 Residual seasonality in an SA difference.** The wedge is a difference of two SA series, so the monthly effects model residual seasonality. If there is little of it, eleven effects fit noise. A scale of 30 thousand may be too loose for such a difference.
- **A4.4 Interventions and official adjustment.** The statistical agency may already treat some known events in its own seasonal adjustment. If so, an intervention imposed from an announcement double-counts or mis-sizes the effect.
- **A4.5 Short sample.** After masking, the history is short for eleven monthly effects, and shorter still for the evolving alternative, in which one shared drift scale only weakly identifies drift concentrated in a single month.
- **A4.6 Release equality.** See X3.

#### Evaluation criteria

- A wedge backtest against the monthly seasonal-mean baseline, scored by CRPS, interval coverage and point error under §5.6.
- For the alternatives: a posterior predictive check for variance leakage between components, and a check that seasonal drift after 2021 is recovered.
- Overlap of prior and posterior for $\sigma_{\mathrm{sea}}$ and $\sigma_{W}$.
- The additivity diagnostic of X6 on the full history.

#### Open questions for the reviewer

Q16 to Q18 in §6.

### 5.5 C5 — Posterior computation

#### Notation

No additions to §4.

#### Problem formulation and data-generating story

For a state-space leg let $\theta$ be the static parameters, $\omega$ the mixture variables, $x_{1:T}$ the latent path and $y$ the unmasked observations. The target factorizes as

$$
p(\theta,\omega,x_{1:T}\mid y) = p(\theta,\omega\mid y) p(x_{1:T}\mid\theta,\omega,y),
\qquad
p(\theta,\omega\mid y)\propto p(\theta)p(\omega\mid\theta)p(y\mid\theta,\omega). \tag{C5.1}
$$

Given $(\theta,\omega)$ the leg is linear and Gaussian. So $p(y\mid\theta,\omega)$ is available in closed form and $p(x_{1:T}\mid\theta,\omega,y)$ can be sampled exactly. The estimand is a set of draws from the joint posterior and from every predictive functional defined in §2 and §5.1 to §5.4.

#### Estimation / inference procedure

**Step 1: marginal likelihood by filtering.** With the state-space form $x_{t} = F x_{t-1} + \delta_{t}^{x} + \text{innovation}$, innovation covariance $Q_{t}$, and $y_{t} = H_{t}x_{t} + \delta_{t}^{y} + \text{error}$, error covariance $R_{t}$, the recursion for $t = 1,\dots,T$ has three parts. Prediction:

$$
m_{t\mid t-1} = F m_{t-1\mid t-1} + \delta_{t}^{x}, \qquad P_{t\mid t-1} = F P_{t-1\mid t-1}F^{\top} + Q_{t}.
$$

Innovation:

$$
e_{t} = y_{t} - H_{t} m_{t\mid t-1} - \delta_{t}^{y}, \qquad V_{t} = H_{t} P_{t\mid t-1}H_{t}^{\top} + R_{t}.
$$

Update:

$$
G_{t} = P_{t\mid t-1}H_{t}^{\top}V_{t}^{-1}, \qquad m_{t\mid t} = m_{t\mid t-1} + G_{t} e_{t}, \qquad P_{t\mid t} = (I - G_{t}H_{t}) P_{t\mid t-1} (I - G_{t}H_{t})^{\top} + G_{t}R_{t}G_{t}^{\top}. \tag{C5.2}
$$

The log-likelihood is the sum of the Gaussian log-densities of the innovations:

$$
\log p(y\mid\theta,\omega) = -\tfrac{1}{2}\sum_{t=1}^{T}\Big[\log\det\big(2\pi V_{t}\big) + e_{t}^{\top}V_{t}^{-1}e_{t}\Big]. \tag{C5.3}
$$

The covariance update is in the symmetric form shown, which stays positive semi-definite, and $V_{t}$ is factorized by Cholesky. A masked observation keeps its position in $y_{t}$ and its variance is inflated by a large factor ($10^{6}$ by default), so its gain and likelihood contribution are negligible. The factor is checked against the largest finite variance in each snapshot. If it does not dominate, a larger factor or exact exclusion is used.

**Step 2: sampling static parameters and mixture variables.** $(\theta,\omega)$, and the innovations of any path that is not marginalized, are sampled by NUTS on the unconstrained space. The log target is the log prior plus (C5.3). Hierarchical parameters are non-centered. Chains start near prior medians.

**Step 3: latent paths.** For each retained draw, one forward filter and one backward sampling pass (Carter and Kohn 1994) draw $x_{1:T}$ from its exact conditional. Latent components and predictive functionals are computed draw by draw.

**C4.** The wedge model has no latent path. The same sampler is applied directly.

**Settings.** Four chains, 4,000 warm-up and 3,000 retained iterations each, target acceptance 0.95, tree depth at most 10. A development setting of two chains with 2,000 warm-up and 2,000 retained iterations is allowed, with the same diagnostic thresholds.

**Exactness requirement.** The likelihood must integrate over the filtering distribution. Scoring observations against fixed smoothed state means is not permitted. It uses the data twice and drops state uncertainty, which makes intervals too narrow.

**Alternatives.**

- *Conjugate update of the mixture variables.* $\theta$ is sampled by NUTS with states and nothing else marginalized, and the mixture variables are drawn in a separate step from their exact conditional given one state path drawn by a simulation smoother at the current $\theta$:

$$
\omega_{j,t}\mid\cdot \sim \mathrm{InvGamma}\Big(\frac{\nu_{j}+1}{2}, \frac{\nu_{j} + \hat{\epsilon}_{j,t}^{2}/\sigma_{j,t}^{2}}{2}\Big). \tag{C5.4}
$$

This removes one variable per observation from the gradient-based block. It is a partially collapsed scheme, and the order of its steps matters for correctness.
- *Warm start.* Initial values and the sampler's metric taken from a cheap approximation to the posterior (a quasi-Newton variational fit or a Laplace approximation), to shorten warm-up. The sampler itself stays exact.
- *Scalar observation updates.* The filter processes one observation at a time, which is exact when $R_{t}$ is diagonal and lets masked observations be skipped exactly.
- *State sampling with conjugate updates.* States are drawn by forward filtering and backward sampling, and parameters are drawn from closed-form conditionals under Gaussian and inverse-gamma priors. This gives up marginalization, needs interweaving of parameterizations to mix across loadings and factor path, and requires replacing the informative non-conjugate priors. It is held as a fallback.
- *Microcanonical samplers.* An unadjusted Langevin-type sampler, whose bias is of second order in the step size, and its Metropolis-adjusted version, which is exact. They are admitted only through the benchmark below.

#### Assumptions and limitations

- **A5.1 Conditional Gaussianity.** Exact marginalization needs every non-Gaussian element in scale-mixture form. Any other non-Gaussian element, such as a volatility path, must be sampled, which adds a dimension per month.
- **A5.2 Large mixture block.** By default one mixture variable per unmasked observation is sampled with the static parameters: hundreds to thousands of heavy-tailed variables. If degrees of freedom are small, this block can shrink the step size and lengthen trajectories.
- **A5.3 Diagnostics are necessary, not sufficient.** A clean diagnostics gate does not show that the posterior is right. Correctness is checked by coverage on simulated data.
- **A5.4 Approximate masking.** Variance inflation approximates exclusion. If the inflation factor does not dominate the largest real variance, masked values leak into the likelihood.
- **A5.5 Bias tolerance tied to the reference.** The benchmark's bias tolerance is a multiple of the reference's Monte Carlo error. That error shrinks as the reference grows, so the tolerance has no fixed meaning in jobs.
- **A5.6 Order of partially collapsed steps.** The conjugate update is valid only if the mixture draw is a true conditional draw given a state path drawn at the current parameters. With a different order the chain can converge to the wrong distribution.

#### Evaluation criteria

- **Diagnostics gate, fail closed.** A fit is rejected unless there are no divergent transitions, split R-hat is at most 1.01, bulk ESS is at least 400 for every parameter, and BFMI is at least 0.30. A missing or non-finite diagnostic is a failure. A posterior median of any $\nu_{j}$ below 2.5 raises a warning.
- **Simulated coverage.** On data simulated from the model, intervals for latent paths and for predictive observations attain nominal 50, 80 and 95 percent coverage. This gate applies to every change to the filter or the sampler.
- **Parameter recovery.** On simulated data, posterior means fall within stated bands of the true values. Thresholds looser than the production gate are allowed here only when labeled as identifiability checks.
- **Agreement with the reference.** Any computational alternative must reproduce the default's posterior and published functionals on real data within Monte Carlo error.
- **Sampler-substitution benchmark.** The model, parameterization, data and reported functionals are identical across arms.
  - Two posteriors are tested: the final aggregate posterior of C1, and a posterior with materially higher sampled dimension (C3 with a sampled factor path, a model with a sampled volatility path, or the most detailed industry frontier). No sampler is promoted on one posterior alone.
  - Arms: the default at production settings; the unadjusted microcanonical sampler, with step size tuned to an energy-error variance of $10^{-4}$ per dimension and one halving allowed if it fails the bias test; the adjusted microcanonical sampler with its default tuning.
  - Efficiency: the primary metric is the minimum bulk ESS over parameters per gradient evaluation after warm-up. The unadjusted sampler must reach five times the default, and the adjusted sampler twice. Both must reach twice the default's ESS per unit time on a fixed class of device.
  - Bias: for every published functional $\varphi$ fixed in advance (posterior means of the headline nowcasts, their 10th and 90th percentiles, selected revision probabilities and truth functionals),

$$
z_{\varphi} = \frac{\hat{\varphi}_{\mathrm{alt}} - \hat{\varphi}_{\mathrm{ref}}}{\sqrt{\mathrm{MCSE}_{\mathrm{alt}}^{2} + \mathrm{MCSE}_{\mathrm{ref}}^{2}}}, \tag{C5.5}
$$

  and the unadjusted sampler passes only if every $\lvert z_{\varphi}\rvert$ is below 2 and every absolute deviation is below half of the reference's MCSE.
  - Reference: eight chains with at least 20,000 retained draws each, or continued until the minimum bulk ESS reaches 40,000.
  - Replication: five replications of eight chains with 2,000 retained draws, extended if the minimum bulk ESS is below 400, with shared starting points across arms.
  - Decision: the adjusted sampler may become a selectable exact path only if it passes efficiency on both posteriors, has clean diagnostics, fails tuning in at most one replication of five, and agrees with the reference within Monte Carlo error. The default stays the reference until a separate decision promotes it. The unadjusted sampler may be used for exploration only, never for published runs, and only if it passes efficiency and bias on both posteriors. Its R-hat is read as agreement between chains and never as evidence of no bias.

#### Open questions for the reviewer

Q19 and Q20 in §6.

### 5.6 C6 — Real-time evaluation and adoption protocol

#### Notation

No additions to §4.

#### Problem formulation and data-generating story

At each monthly forecast origin every arm produces predictive draws for each target from a snapshot fixed before fitting. The print-level backtest uses at least 24 origins. Arms share origins, snapshots, seeds and draw counts, and an ablation changes inputs or configuration and nothing else. The estimands are expected score differences between arms and against external competitors, and calibration functionals of each arm's predictive distributions.

**Tracks of actuals.** Each has its own availability mask, and differences in sample are reported and not hidden behind a common window.

- First, second and third print of total private employment.
- Best available: the latest admissible published value. Months in which it differs from the first print by more than 150 thousand are flagged as benchmark splices and left out of this track's metrics.
- Benchmark basis: available only for months whose benchmark year has closed.
- First print of total nonfarm employment.

**Competitors and baselines.**

- The consensus survey median of forecasts for the first print: head to head, and in a pre-specified predictive pool with the model. The estimated pool weight is a primary diagnostic. A stable weight near zero is a valid negative finding.
- A real-time rolling autoregression fitted to first prints only.
- A revision vector autoregression (Kishor and Koenig 2012) and, where available, a news-and-noise revision model (Jacobs and van Norden 2011).
- The monthly seasonal mean for the wedge.
- The nested reduced forms needed for nested-model tests.

#### Estimation / inference procedure

**Scores and tests, for every target.**

- CRPS, the primary density score.
- Root mean squared error and mean absolute error.
- The MZ regression with a joint Wald test of zero intercept and unit slope.
- The GW test of conditional predictive ability, the primary test.
- The DM test with a heteroskedasticity-and-autocorrelation-consistent variance and the HLN correction.
- The Clark–West statistic for nested comparisons, as a secondary result, because the state-space model nests the baselines only loosely.
- PIT values: the share of predictive draws at or below the actual. Under calibration they are uniform.
- Empirical coverage of central 50, 80 and 95 percent intervals, and interval width given coverage.
- A news-against-noise decomposition of revisions, from the correlation of each revision with the earlier and with the later value.
- The forecastable share: one minus the ratio of the target's sampling variance to its sample variance, floored at zero. The sampling variance is read from the technical documentation of the relevant release. Published values have differed across releases, so no single value is fixed.

**Verdict rule.** Every decision about a model arm, a channel, an error structure or a sampler uses shared origins, seeds, snapshots and target definitions.

- Direction is the sign of the loss differential. Conditional significance is the GW test. The DM test with the HLN correction is reported alongside.
- *Keep* requires lower CRPS, a favorable sign, and no loss of coverage at 50, 80 and 95 percent.
- *Simplify* requires passing an equivalence test with a pre-registered margin. Failure to reject a difference is not evidence of equivalence.
- *Remove* requires statistically supported degradation.
- An underpowered non-rejection resolves to keeping the incumbent until there is more power.
- A structural extension never replaces the incumbent before its gate passes.

**Revision-system evaluation.** As in §5.1: the MZ regression of realized revisions on predicted ones over the long history, and the news-and-noise consistency check.

**Robustness checks archived before any structural extension becomes the incumbent.**

1. Private-wedge dependence off against copula-adjusted.
2. Sensitivity to removing or masking the SA channel.
3. Six-harmonic seasonal overlaid on published seasonal factors.
4. Annual against monthly seasonal steps.
5. Prior against posterior for weakly identified scales and biases.
6. Sensitivity to the vintage of the sampling-error floor.
7. Draw-based headline against the transformed posterior-mean path.
8. Additivity of national aggregates.
9. Consensus pool weight.
10. Simulated coverage of the filter.
11. Deterministic against stochastic birth-death.
12. National and domain observations on and off in the industry leg.
13. Each proposed branch refinement against its parent leaf.

#### Assumptions and limitations

- **A6.1 Short print-level sample.** With about two dozen origins the DM and GW tests have low power, and the HLN correction fixes size, not power. Results from this backtest are described as low-powered. The long revision history carries the weight for the print system.
- **A6.2 Consensus archive.** The head-to-head comparison needs a real-time archive of the consensus median aligned to the origins. The consensus also embeds information outside the model, such as announced strikes, weather and changes of method. If the archive is revised or misaligned, the comparison is biased.
- **A6.3 Sampling floor only.** The forecastability floor uses published sampling error. Nonsampling error from nonresponse and from the birth-death model is left out. If nonsampling error is material, the ceiling on attainable accuracy is too generous.
- **A6.4 Many comparisons.** Many arms pass through many gates with pairwise tests and no correction for multiplicity. If nothing is done, some adoptions will be false positives.
- **A6.5 Stable loss differentials.** The tests assume loss differentials that are stable enough over the backtest. Pandemic months and benchmark-heavy periods strain that assumption.
- **A6.6 Mixed vintages in best-available actuals.** That track combines values at different stages of revision. The benchmark-basis track is short and lagged.

#### Evaluation criteria

The protocol is fixed before results are seen: targets, origins, equivalence margins, thresholds and the list of published functionals are registered in advance. Results from the print-level backtest are labeled low-powered. Negative results are kept. Beyond these rules, none known.

#### Open questions for the reviewer

Q21 to Q23 in §6.

## 6. Open questions for the reviewer

**Identification and measurement**

1. **Q1.** With CES and QCEW as the only measurements, every channel loads $g_{t}^{\mathrm{c}} + b_{t}$. Is there a defensible way to identify a continuing-units component separately, or should the split be collapsed into one latent growth process with covariate effects?
2. **Q2.** Is the print system identified without leaning on the near-unit loading priors: three prints sharing one unit-loaded $\eta_{t}$, each with its own bias, loading and Student-t noise, anchored by QCEW? Would an explicit news-and-noise parameterization be better identified from the revision triangle?
3. **Q3.** Later prints add respondents. Should $\eta_{t}$ load with rank-specific coefficients tied to published collection rates, or be replaced by nested sample errors? What does the equal-loading simplification cost in revision calibration?
4. **Q4.** $\eta_{t}$ is white noise across months. Given the overlap of the survey sample from month to month, is serial correlation in the sampling error of monthly changes material for the print, revision and announced-change predictives?
5. **Q5.** The SA prints and the NSA channel are both observed with only $\eta_{t}$ in common. Is that an adequate treatment of two transforms of one sample, or should one transform be dropped?
6. **Q6.** QCEW enters in three ways: as the anchor of latent growth, as the main ingredient of the benchmark behind the pins, and as an input to the survey's own birth-death model. How should that dependence be modeled? Is a unit loading with no bias defensible given QCEW's own revisions and its behavior at quarter boundaries?
7. **Q7.** The QCEW level anchor in C3 is specified only as a tight observation with non-zero noise at the newest published month. What is the right formal construction, and does it add information beyond the monthly QCEW growth observations?
8. **Q8.** In C1 the birth-death term enters the QCEW channel. In C3 it does not, and the C3 QCEW channel carries a free scope term while C1's has none. Which treatment is right? In C3, where should the mean growth of a leaf enter, and does a free term in every QCEW channel leave the location of leaf growth identified?

**Seasonality, birth-death and first-print bias**

9. **Q9.** The SA target embeds concurrent seasonal adjustment. Is an internal Fourier seasonal on NSA channels, whether annual-step, monthly-step or static, coherent with a first-print SA target? Or should the SA target be modeled with no internal seasonal at all?
10. **Q10.** Since January 2026 the survey's birth-death forecasts respond to current sample information. How should that change of process be represented: an era break, a stochastic birth-death state by default, or covariates?
11. **Q11.** For the first-print bias, which of era effects, collection-rate covariates and a random-walk residual does the literature on payroll revisions support? Are those covariates available in real time over the whole history?

**Truth layer**

12. **Q12.** Is the scope wedge worth carrying with about one pin a year? Is the loading-12 approximation adequate, and how should the NSA and SA bases of the benchmark be reconciled in the pins?

**Industry leg**

13. **Q13.** The national prints reuse survey information already present in the leaf CES channels. Is keeping them, tied to the leaves only through a shared error state, sound? What gain does the literature on disaggregate information for aggregate forecasts lead one to expect?
14. **Q14.** Is one common factor enough? With the factor innovation variance fixed at one, how should the priors for the loadings be scaled? The documented center of one is not on the scale of monthly log growth.
15. **Q15.** How sensitive are leaf and aggregate results likely to be to static against stochastic leaf seasonals, to the choice of frontier, and to informative hyperpriors over groups of two to four children?

**Government wedge and composition**

16. **Q16.** Is residual seasonality in a difference of two SA series well supported, or do eleven monthly effects fit noise? Are scales of 30 thousand too loose? Is there a better treatment of interventions that official adjustment may already absorb?
17. **Q17.** Release-date equality fails when releases are delayed or combined. What rule keeps the wedge within one vintage without halting?
18. **Q18.** Is a single correlation at assembly adequate, or is regime-dependent dependence or a joint model of the two legs needed?

**Computation**

19. **Q19.** Is the conjugate update of the mixture variables valid as described, and is it preferable to sampling them with the static parameters? Are there better exact schemes for this posterior, and is a Laplace or integrated nested approximation adequate for it?
20. **Q20.** The bias tolerance for the unadjusted sampler is tied to the reference's Monte Carlo error, which shrinks as the reference grows. What tolerance should replace or complement it?

**Evaluation**

21. **Q21.** No measurement of the target month exists before the first print. Where can this design beat revision-aware time-series baselines and the consensus median, and how many origins are needed to show it at conventional power?
22. **Q22.** Many arms and gates are judged by pairwise tests. Should adoption use a model confidence set, weighted likelihood-ratio tests of densities, and a correction for false discoveries?
23. **Q23.** The forecastability floor uses sampling error only. How should nonsampling error enter it?
24. **Q24.** The prior median for the stationary standard deviation of continuing-units growth is 0.013 in monthly log points, several times the month-to-month dispersion of private employment growth outside the pandemic. Is that scale intended?
