# Primordial composition in accreting Pop III protostar and star models (with short halo-free / SIGO context)

Scope note: the coordinator redirected this brief. Here "pure-baryonic" means the gas composition (primordial H plus He, no heavier elements). It does not mean dark-matter-free. The main topic is how accreting metal-free protostar and star models set up the primordial composition, and whether its details matter. Halo-free (SIGO) and sheet- or filament-fed supply are covered only briefly, as context (Q0).

Verification method:
- Bibliographic data (authors, year, journal, volume, page, DOI) were checked against the arXiv API and the Crossref API.
- Composition values and quoted statements were taken from the arXiv full text (PDF to text) of each paper, at the line ranges noted.
- "Verified biblio only" means the record exists but I did not read the body text.
- Independence tags:
  - "Tokyo/Omukai–Hosokawa group" covers Omukai & Palla, Hosokawa & Omukai, Hosokawa et al. Their stellar codes descend from the Stahler–Palla–Salpeter scheme.
  - "Geneva/GENEC" covers Haemmerlé, Nandal, Ekström, Murphy and Meynet.
  - "Umeda–Nomoto code" is Ohkubo et al.
  - "KEPLER" is Woods et al.
  - "MESA" covers Lee & Yoon, Larkin et al. and Sharda et al.
  - "Padova" is Marigo et al.
  - "Tan–McKee analytic" is Tan & McKee.

Key unit conversion, used in several inferences below (my arithmetic, not from a paper): deuterium mass fraction X_D = 2 · (D/H) · X_H. With X_H ≈ 0.75, D/H = 2.5×10⁻⁵ gives X_D ≈ 3.8×10⁻⁵.

---

## Q0 (context only). Halo-free / SIGO and sheet- or filament-fed first-star formation

### Takeaway
The SIGO literature comes almost entirely from one collaboration (the UCLA "Supersonic Project": Naoz, Lake, Chiou, Williams and others). Nakazato et al. (Yoshida group) and a 2025 IMF paper co-authored with Grudić are the main additions. Star formation in SIGOs has been simulated down to an IMF, and that IMF is top-heavy. I found no paper that follows protostellar or stellar structure (radius, luminosity, hydrogen-burning onset) for a star fed in a halo-free or sheet- or filament-fed geometry.

### Cited Findings
- The SIGO concept (gas objects offset from dark matter by the baryon–DM streaming velocity) starts with Naoz, S. & Narayan, R. 2014, "Globular clusters and dark satellite galaxies through the stream velocity", ApJL 791, L8, doi:10.1088/2041-8205/791/1/L8 (verified biblio only) — [Crossref](https://doi.org/10.1088/2041-8205/791/1/L8)
- Popa, Naoz, Marinacci & Vogelsberger 2016, "Gas-rich and gas-poor structures through the stream velocity effect", MNRAS 460, 1625–1639, doi:10.1093/mnras/stw1045 (verified biblio only) — [Crossref](https://doi.org/10.1093/mnras/stw1045)
- Supersonic Project series, all verified on arXiv and Crossref (biblio only unless noted):
  - Chiou et al. 2018, MNRAS 481, 3108–3117, arXiv:1809.05097 — [arXiv](https://arxiv.org/abs/1809.05097)
  - Chiou et al. 2019, ApJL 878, L23, arXiv:1904.08941 — [arXiv](https://arxiv.org/abs/1904.08941)
  - Chiou et al. 2021, "To cool or not to cool SIGOs?", ApJ 906, 25, arXiv:2008.02808 — [arXiv](https://arxiv.org/abs/2008.02808)
  - Lake et al. 2021, ApJ 922, 86, arXiv:2104.11226 — [arXiv](https://arxiv.org/abs/2104.11226)
  - Lake et al. 2023, "The Early Evolutionary Path of SIGOs", ApJ 943, 132, arXiv:2208.05987 — [arXiv](https://arxiv.org/abs/2208.05987)
  - Williams et al. 2023, ApJ 945, 6, arXiv:2211.02066 — [arXiv](https://arxiv.org/abs/2211.02066)
  - Lake et al. 2023, "Star Formation in Early Star Clusters without Dark Matter", ApJL 956, L7, arXiv:2306.01047 — [Crossref](https://doi.org/10.3847/2041-8213/acfa9b)
  - Lake et al. 2024, "Early Star Formation with the Streaming Velocity", ApJ 973, 115, arXiv:2405.14938 — [Crossref](https://doi.org/10.3847/1538-4357/ad6762)
- Nakazato, Chiaki, Yoshida et al. 2022, "H₂ cooling and gravitational collapse of supersonically induced gas objects", ApJL 927, L12, arXiv:2111.10089. This is a different group (Tokyo) from the UCLA series (verified biblio only). — [arXiv](https://arxiv.org/abs/2111.10089)
- Lake, Grudić, Naoz, Yoshida, Williams, Burkhart, Marinacci, Vogelsberger & Chen 2025, "The Stellar Initial Mass Function of Early Dark Matter-free Gas Objects", ApJL 985, L6, arXiv:2410.02868:
  - The abstract says it is the first to follow star formation in SIGOs to an IMF, and that "first dark matter-less star clusters are top-heavy, meaning that they have a flatter IMF slope".
  - Its chemistry includes non-equilibrium H₂ and deuterium chemistry but no metal-line cooling (full text, around line 230).
  - [arXiv](https://arxiv.org/abs/2410.02868); [Crossref](https://doi.org/10.3847/2041-8213/add347)
- Streaming-velocity effects inside halos (context, verified biblio only):
  - Hirano, Hosokawa, Yoshida & Kuiper 2017, Science 357, 1375–1378, doi:10.1126/science.aai9119 — [Crossref](https://doi.org/10.1126/science.aai9119)
  - Schauer et al. 2017, MNRAS 471, 4878–4884, doi:10.1093/mnras/stx1915 (direct-collapse black holes under streaming) — [Crossref](https://doi.org/10.1093/mnras/stx1915)
- Gao & Theuns 2007 (first stars in filaments, warm dark matter): **UNVERIFIED** in this pass. I believe it is Science 317, 1527, but I did not check it.
- Klessen & Glover 2023, ARA&A (first stars review): **UNVERIFIED** in this pass. I believe it is ARA&A 61, 65.

### Inferences
- The SIGO IMF work uses sink or star-particle methods. None of the SIGO papers I identified couples an accretion history to a protostellar-structure code. The brief's "missing result" (protostar evolution under halo-free, sheet- or filament-fed accretion) appears to be genuinely open. This is based on titles and abstracts plus one full text (Lake et al. 2025), so a full-text check of Lake et al. 2023/2024 is advisable.

### Gaps
- I did not verify any sheet- or pancake-fragmentation paper for primordial gas. The Gao & Theuns filament paper also remains UNVERIFIED.

---

## Q1. Which initial composition do accreting Pop III models adopt, and does anyone compare compositions?

### Takeaway
No two codes use the same primordial mixture:
- Y ranges from 0.23 to 0.2484 (0.25 in MESA work).
- Deuterium is either absent, at about BBN level, or about 30% above BBN.
- Only two papers include ³He, and only one includes ⁷Li.
- No accreting Pop III paper systematically compares primordial compositions.
- The only composition comparison inside an accreting code is metal-free against solar (Hosokawa & Omukai 2009).

### Cited Findings (adopted composition, by paper)
- **Omukai & Palla 2003** (Tokyo/Omukai), "Formation of the First Stars by Accretion", ApJ 589, 677–687, arXiv:astro-ph/0302345, doi:10.1086/374810:
  - The opacity tables are for "X = 0.72, Y = 0.28" (Lenzuni et al. 1991 below 7000 K) and OPAL with X = 0.70 above.
  - The authors state: "Although the primordial He abundance is about Y = 0.24 … we used rather high value of Y ≳ 0.28 … because of the lack of opacity tables for primordial gas. This causes no significant error."
  - This "no significant error" claim is asserted, not demonstrated. **single-source**
  - [arXiv](https://arxiv.org/abs/astro-ph/0302345)
- **Tan & McKee 2004** (Tan–McKee analytic), "The Formation of the First Stars I.", ApJ 603, 383–400, arXiv:astro-ph/0307414, doi:10.1086/381490:
  - Adopts "X = 0.76 and Y = 0.24" (so μ = 1.22 m_H in the atomic phase).
  - Adopts D/H = 2.2×10⁻⁵ (Pettini & Bowen 2001).
  - [arXiv](https://arxiv.org/abs/astro-ph/0307414)
- **Hosokawa & Omukai 2009** (Tokyo/Omukai), "Evolution of Massive Protostars with High Accretion Rates", ApJ 691, 823–846, arXiv:0806.4122:
  - Fiducial deuterium is [D/H] = 2.5×10⁻⁵ by number, chosen "following previous work (SST80a, PS91) for comparison".
  - "noD" runs drop deuterium entirely.
  - Most runs are at Z = 0.02. Only MD3-z0, MD3x3-z0 and MD5-z0 are metal-free.
  - [arXiv](https://arxiv.org/abs/0806.4122)
- **Ohkubo, Nomoto, Umeda, Yoshida & Tsuruta 2009** (Umeda–Nomoto code), ApJ 706, 1184–1193, arXiv:0902.4573:
  - Adopts mass fractions "X(H) = 0.753, X(D) = 2×10⁻⁵, X(³He) = 2×10⁻⁵, X(⁴He) = 0.247, and X(⁷Li) = 2×10⁻¹⁰".
  - This is the only accreting model found that carries a full BBN-like set (D, ³He, ⁷Li).
  - [arXiv](https://arxiv.org/abs/0902.4573)
- **Lee & Yoon 2016** (MESA), "On the Role of the ΩΓ Limit in the Formation of Population III Massive Stars", ApJ 820, 135, arXiv:1603.02690:
  - ⁴He = 0.23, ³He = 1×10⁻⁵, ²H = 2×10⁻⁵ (mass fractions), with the remainder ¹H.
  - Accreted matter has the same composition.
  - [arXiv](https://arxiv.org/abs/1603.02690)
- **Haemmerlé, Woods, Klessen, Heger & Whalen 2018** (GENEC), "The evolution of supermassive Population III stars", MNRAS 474, 2757–2773, arXiv:1705.09301, doi:10.1093/mnras/stx2919:
  - "X = 0.7516 … Y = 0.2484 … Z = 0", with deuterium mass fraction X₂ = 5×10⁻⁵ (from Bernasconi & Maeder 1996; Behrend & Maeder 2001).
  - Accreted gas has the same composition.
  - [arXiv](https://arxiv.org/abs/1705.09301)
- **Nandal et al. 2024a** (GENEC), "The evolution and impact of ~3000 M⊙ stars in the early Universe", A&A 685, A159, arXiv:2309.04435:
  - H = 0.7516, He = 0.2484, ²H = 5×10⁻⁵, "as in Murphy et al. (2021)".
  - [arXiv](https://arxiv.org/abs/2309.04435)
- **Nandal, Zwick, Whalen et al. 2024** (GENEC), "The Evolution of Accreting Population III Stars at 10⁻⁶–10³ M⊙/yr", A&A 689, A351, arXiv:2407.06994:
  - X = 0.7516, Y = 0.2484, Z = 0 "consistent with Murphy et al. (2021)", plus X₂ = 5×10⁻⁵.
  - The authors state "we have only considered primordial compositions here".
  - [arXiv](https://arxiv.org/abs/2407.06994)
- **Nandal, Topalakis, Tan et al. 2026** (GENEC + dark-matter annihilation), "The evolution of protostars powered by dark matter annihilation. I.", A&A (2026; volume not yet in Crossref), doi:10.1051/0004-6361/202556205, arXiv:2507.00870:
  - X = 0.7516, Y = 0.2484 "identical to the Pop III values adopted by Nandal et al. (2024c)".
  - [arXiv](https://arxiv.org/abs/2507.00870)
  - Companion paper: Topalakis, Nandal & Tan 2025, arXiv:2510.00216 (journal not verified).
- **Murphy et al. 2021** (GENEC, non-accreting reference grid). The correct title is "Grids of stellar models with rotation – V. Models from 1.7 to 120 M⊙ at zero metallicity", MNRAS 501, 2745–2763, arXiv:2012.07420, doi:10.1093/mnras/staa3803. Note that this is paper **V**, not VI. — [Crossref](https://doi.org/10.1093/mnras/staa3803)
- **Woods et al. 2017** (KEPLER), ApJL 842, L6, arXiv:1703.07480: "The accreted material is assumed to be of the same primordial composition as the cloud…". I did not find exact X/Y values in the extracted text. — [arXiv](https://arxiv.org/abs/1703.07480)
- **Woods et al. 2021** (KEPLER), ApJ 915, 110, arXiv:2102.08963: initial models have "primordial compositions" with T_c = 1.2×10⁶ K "capable of sustaining deuterium burning". So deuterium is present, but I did not extract its value. — [arXiv](https://arxiv.org/abs/2102.08963)
- **Sharda et al. 2025** (MESA coupled to an RMHD accretion history), MNRAS 541, L1–L7, arXiv:2501.12734:
  - "metal-free composition (X = 0.75, Y = 0.25, Z = 0)", with initial mass 1 M⊙.
  - The composition statement does not mention D.
  - [arXiv](https://arxiv.org/abs/2501.12734)
- **Larkin, Gerasimov & Burgasser 2023** (MESA, non-accreting ZAMS grid; AJ 165, 2; arXiv:2210.09185):
  - Evolutionary models use Y = 0.25 "based on the Planck measurement … taken to the nearest percent to match the default precision in MESA".
  - Atmospheres use Y = 0.2448 (Valerdi et al. 2021). The paper is internally inconsistent by 0.005 in Y.
  - [arXiv](https://arxiv.org/abs/2210.09185)
- Non-accreting zero-metallicity grids, for comparison:
  - Marigo, Girardi, Chiosi & Wood 2001 (Padova), A&A 371, 152–173, arXiv:astro-ph/0102253: "X = 0.77 and Y = 0.23". — [arXiv](https://arxiv.org/abs/astro-ph/0102253)
  - Marigo, Chiosi & Kudritzki 2003, A&A 399, 617–630, arXiv:astro-ph/0212057: Y₀ = 0.23. — [arXiv](https://arxiv.org/abs/astro-ph/0212057)
  - Ekström et al. 2008 (GENEC), A&A 489, 685–698, arXiv:0807.0573: "X = 0.76, Y = 0.24". — [arXiv](https://arxiv.org/abs/0807.0573)
- **Composition comparison inside an accreting code**: Hosokawa & Omukai 2009 compare Z = 0 with Z = 0.02 at 10⁻³ M⊙/yr:
  - Swelling and Kelvin–Helmholtz contraction start earlier at Z = 0 (7 M⊙ against 10 M⊙), "Owing to the lack of heavy elements, the opacity is lower".
  - The ZAMS arrives later at Z = 0 (50 M⊙ against 30 M⊙).
  - **single-source** for this accreting-code metallicity contrast. Nandal et al. 2024 (A&A 689) also show Pop III birthlines shifted to lower T_eff than solar, from the same Geneva code family; this is independent of the Tokyo group.
  - [arXiv HO09](https://arxiv.org/abs/0806.4122); [arXiv Nandal 2024](https://arxiv.org/abs/2407.06994)

### Inferences
- Agreement by code family:
  - The Geneva/GENEC family consistently uses X = 0.7516, Y = 0.2484 (inherited from Murphy et al. 2021).
  - MESA-based work uses Y = 0.25 (Larkin; Sharda) or 0.23 (Lee & Yoon).
  - Padova uses 0.23. Ohkubo uses 0.247.
  - So the field's Y spans 0.23–0.25. That spread is larger than the BBN or Planck uncertainty (my inference; Planck and Aver values not re-checked here).
- Deuterium relative to BBN. Converting adopted D to D/H by number (my arithmetic, X_H ≈ 0.75):
  - GENEC X₂ = 5×10⁻⁵ gives D/H ≈ 3.3×10⁻⁵, about 30% above BBN.
  - Ohkubo and Lee & Yoon X_D = 2×10⁻⁵ give D/H ≈ 1.3×10⁻⁵, about half of BBN.
  - Hosokawa & Omukai's [D/H] = 2.5×10⁻⁵ and Tan & McKee's 2.2×10⁻⁵ are close to BBN.
  - Several adopted D values were inherited from present-day star-formation work ("SST80a, PS91"; "Bernasconi & Maeder 1996"), not set from BBN.
- Ionization state: none of the protostar papers I read state an initial ionization state as a free parameter. It is set by the EOS from (T, ρ), and the accreted envelope is "cold", with surface entropy (e.g. Woods 2017).

### Gaps
- I did not find in the extracted text the exact X/Y used for the Z = 0 runs of Hosokawa & Omukai 2009, Hosokawa et al. 2012 (ApJ 756, 93), Hosokawa et al. 2013 (ApJ 778, 178), Smith et al. 2012 (MNRAS 424, 457) or the KEPLER runs. Checking these needs a closer read or the code papers.
- Stahler, Palla & Salpeter 1986 (ApJ 302, 590, doi:10.1086/164018) is the original primordial-protostar paper. Its bibliographic record is verified, but I could not read its composition values because only scanned ADS copies exist.
- I found no paper that runs the same accreting Pop III model with different primordial mixtures (for example with or without ³He, Y = 0.23 against 0.25).

---

## Q2. How is deuterium burning treated, and does BBN-level D versus no D change swelling, contraction or burning onset?

### Takeaway
At Pop III-typical accretion rates (≳10⁻³ M⊙/yr), multiple groups and codes agree that D burning is energetically minor and does not set the swelling or KH-contraction phases. The swelling is due to entropy redistribution (the "luminosity wave"), not to D shell burning.

The only explicit sensitivity test to the D abundance value has two limits:
- It was done at solar metallicity and a low accretion rate (10⁻⁵ M⊙/yr).
- It found high sensitivity of the convective structure to [D/H] in the 1–3×10⁻⁵ range.

No paper tests BBN-level D against zero D for a metal-free protostar at low (≲10⁻⁴ M⊙/yr) accretion rates.

### Cited Findings
- **Result A: "D burning is unimportant / does not drive swelling at high Ṁ"**. Supporting papers and their independence:
  1. Omukai & Palla 2003 (Tokyo/Omukai):
     - "Under the high accretion rates considered here, however, D-burning plays a minor role".
     - At low Ṁ, the D-burning episode near 3 M⊙ shows "deuterium is hardly consumed with no significant consequences on the evolution".
     - In conclusions: "deuterium burning and the pp-chain do not produce enough energy to counteract … Kelvin-Helmholtz contraction".
     - No no-D control run was found in the text. — [arXiv](https://arxiv.org/abs/astro-ph/0302345)
  2. Hosokawa & Omukai 2009 (Tokyo/Omukai, same group as 1, separate code version):
     - "the swelling is not due to the shell burning of deuterium … Even in the run without deuterium burning (MD3-noD), the swelling is caused by redistribution of entropy".
     - This explicitly contradicts Palla & Stahler (1990), who had attributed swelling to D shell burning.
     - Caveat: the noD runs appear to be solar-metallicity, since only "-z0" runs are metal-free. — [arXiv](https://arxiv.org/abs/0806.4122)
  3. Hosokawa, Omukai & Yorke 2012 (Tokyo/Omukai), ApJ 756, 93, arXiv:1203.2613: D-burning energy "contributes only slightly to the luminosity in the stellar interior", citing HO09. This is a restatement, not new evidence. — [arXiv](https://arxiv.org/abs/1203.2613)
  4. Hosokawa et al. 2013 (Tokyo/Omukai), ApJ 778, 178, arXiv:1308.4457: "The energy released by deuterium burning is negligible in comparison to the local luminosity". — [arXiv](https://arxiv.org/abs/1308.4457)
  5. Haemmerlé et al. 2018 (GENEC; **independent code and group**):
     - "Test computations without deuterium confirmed that this features appear in any case. Actually, our computations show that D-burning has no significant impact on the stellar structure".
     - This was tested at 10⁻³–10 M⊙/yr with X₂ = 5×10⁻⁵ against 0. — [arXiv](https://arxiv.org/abs/1705.09301)
  6. Nandal et al. 2024a (GENEC; same code as 5): "deuterium ignites in the core; however, the energy produced from deuterium burning has no impact on the evolution". — [arXiv](https://arxiv.org/abs/2309.04435)
  7. Tan & McKee 2004 (Tan–McKee analytic; **independent**):
     - For realistic Pop III rates the protostar "reaches the D-burning temperature only at relatively high masses (m* ∼ 10 M⊙) so that the star remains radiatively stable, D is quickly depleted".
     - They model the D-burning rate after Nakano et al. (2000). — [arXiv](https://arxiv.org/abs/astro-ph/0307414)
  - Verdict: **multi-source and multi-group** (Tokyo, Geneva, Tan–McKee). Only two explicit no-D control tests exist (HO09 at solar Z; Haemmerlé 2018 at Z = 0 but Ṁ ≥ 10⁻³ M⊙/yr).
- **Result B: "D-burning ignition is delayed to higher mass at high Ṁ"**:
  - HO09 report D ignition at M* ≃ 0.2 M⊙ for 10⁻⁵ M⊙/yr against ≃ 6 M⊙ for 10⁻³ M⊙/yr (solar-Z runs).
  - Tan & McKee 2004 report ~10 M⊙ for Pop III rates.
  - Two groups. HO09's numbers are for solar Z.
  - [arXiv HO09](https://arxiv.org/abs/0806.4122); [arXiv TM04](https://arxiv.org/abs/astro-ph/0307414)
- **Result C: "At low Ṁ, protostellar convective structure is highly sensitive to the D abundance"**:
  - HO09 Appendix B.1, run MD5 at 10⁻⁵ M⊙/yr, **solar metallicity**:
    - At [D/H] = 3×10⁻⁵, convective layers merge and about 97% of the mass is convective at 1 M⊙.
    - At 2.5×10⁻⁵, the convective layer disappears at about 0.6 M⊙.
    - At 1×10⁻⁵, no convective layer forms until about 0.8 M⊙, and the mass–radius relation is "almost same as in the case without deuterium burning".
    - Quote: "a slight difference in input physics affects the internal structure significantly". The later evolution converges ("almost the same as … MD5").
  - **single-source, single group, not metal-free**. — [arXiv](https://arxiv.org/abs/0806.4122)
- **Disagreement on the D-burning role in GENEC low-to-moderate Ṁ models**:
  - Nandal et al. 2024 (A&A 689) report that at about 1 M⊙/yr "The first phase coincides with core deuterium burning and the second phase is driven by hydrogen burning". So a convective-core phase there coincides with D burning.
  - Haemmerlé 2018 (same code) found the convective core "not due to D-burning" by a no-D test.
  - It is not resolved whether "coincides" in Nandal 2024 implies causation. I saw this from the search summary and section headers only, and did not fully read it.
  - [arXiv](https://arxiv.org/abs/2407.06994)
- Treatment details: Haemmerlé 2018 places D burning "in the radiative core for Ṁ ≤ 0.1 M⊙/yr, in the central convective zones for Ṁ ≥ 1 M⊙/yr", followed by shell D burning that tracks the isotherms (T_D ≃ 1–2×10⁶ K). — [arXiv](https://arxiv.org/abs/1705.09301)

### Inferences
- For a metal-free protostar at the low accretion rates possible in some settings (≲10⁻⁴ M⊙/yr), the HO09 solar-Z result suggests that D at BBN level against none could change early convective structure. HO09 reports that the D abundance range 1–3×10⁻⁵ alone spans qualitatively different behaviour, and the BBN value (≈2.5×10⁻⁵) falls inside it. Lower Pop III opacity would modify this. This is my inference; it has not been tested.
- GENEC's X₂ = 5×10⁻⁵ (about 30% above BBN) would matter only in the low-Ṁ regime where HO09 found sensitivity, a regime that GENEC Pop III papers barely sample (Nandal 2024 goes down to 10⁻⁶ M⊙/yr).

### Gaps
- No paper tests metal-free protostars with zero D against BBN D at Ṁ ≲ 10⁻⁴ M⊙/yr.
- No test of the D/H uncertainty itself (about 1%, Cooke, Pettini & Steidel 2018, ApJ 855, 102, doi:10.3847/1538-4357/aaab53; biblio verified, value not re-read).
- Stahler, Palla & Salpeter 1986's D treatment was not read (scanned only).

---

## Q3. With zero initial CNO, how is 3-alpha carbon handled, and how sensitive is the hydrogen-burning onset to it?

### Takeaway
All accreting codes compute ³α carbon production self-consistently from zero initial CNO, without seeding C by hand. They agree that the KH contraction is halted near T_c ≈ 1.0–1.5×10⁸ K, once ³α carbon reaches a trace abundance that activates the CNO cycle. The quoted threshold carbon abundance disagrees between papers by about two orders of magnitude (10⁻¹² against 10⁻¹⁰–10⁻⁹). I found no paper that tests how sensitive the accreting protostar's H-burning onset mass or time is to the ³α rate or to that threshold.

### Cited Findings
- **Result D: "pp-chain alone cannot halt contraction; ³α carbon triggers the CNO cycle, which stops KH contraction near ZAMS at T_c ~10⁸ K"**. Supporting papers:
  1. Omukai & Palla 2003 (Tokyo/Omukai): "the central temperature becomes high enough to synthesize carbon via the CN-cycle [sic] and H-burning becomes a significant source"; "the central temperature remains almost constant at about 10⁸ K". — [arXiv](https://arxiv.org/abs/astro-ph/0302345)
  2. Hosokawa & Omukai 2009 (Tokyo/Omukai): "The KH contraction is not halted until the temperature reaches ≃ 10⁸ K, where a small amount of carbon produced by the He burning enables the operation of the CN cycle (Ezer & Cameron 1971; Omukai & Palla 2003)". — [arXiv](https://arxiv.org/abs/0806.4122)
  3. Hosokawa, Omukai, Yoshida & Yorke 2011 (Tokyo/Omukai), Science 334, 1250–1253, arXiv:1111.3649: "once the relative mass abundance of carbon reaches ∼10⁻¹², CNO-cycle hydrogen burning takes over". — [arXiv](https://arxiv.org/abs/1111.3649)
  4. Hosokawa et al. 2013 (Tokyo/Omukai), supermassive case: "Hydrogen burning begins at M* ≃ 4×10³ M⊙, after which the central temperature is fixed at ≃1.5×10⁸ K … a small amount of carbon is produced in the center through the 3-α process during KH contraction". — [arXiv](https://arxiv.org/abs/1308.4457)
  5. Ohkubo et al. 2009 (Umeda–Nomoto; **independent**): "When the mass fraction of ¹²C reaches X(¹²C) ∼ 10⁻¹⁰ at T_c ∼ 10⁸ K, the CNO cycle starts to produce high enough L_n". The main sequence is reached after about 10⁵ yr at several ×10–100 M⊙. — [arXiv](https://arxiv.org/abs/0902.4573)
  6. Haemmerlé et al. 2018 (GENEC; **independent**): "The energy produced by the 3α-reaction remains negligible … However, the reaction produces enough ¹²C in the centre in order to trigger the CNO cycle"; "central temperature is locked at T_c = 1.26×10⁸ K". — [arXiv](https://arxiv.org/abs/1705.09301)
  7. Nandal et al. 2024a (GENEC): H burning begins at T_c = 1.26×10⁸ K. — [arXiv](https://arxiv.org/abs/2309.04435)
  8. Woods et al. 2017 (KEPLER; **independent**): "the core [produces] a rapid spike in CNO elements through the triple-α process, catalyzing hydrogen burning until the core is stabilized against further contraction". — [arXiv](https://arxiv.org/abs/1703.07480)
  9. Woods et al. 2021 (KEPLER): "the onset of the triple-alpha reaction, quickly producing the CNO abundances needed". — [arXiv](https://arxiv.org/abs/2102.08963)
  - Non-accreting support:
    - Marigo et al. 2001 and 2003 (Padova; **independent**).
    - Ekström et al. 2008 (GENEC).
    - Ezer & Cameron 1971, cited by HO09 as the origin; **UNVERIFIED** here. Crossref returned a different Ezer & Cameron 1971 paper, Ap&SS 10, 52, on mass loss.
  - Verdict: **robust, multi-code** (Tokyo, Umeda–Nomoto, GENEC, KEPLER, Padova).
- **Disagreement: threshold carbon abundance**:
  - Hosokawa et al. 2011: ~10⁻¹² (mass).
  - Ekström et al. 2008: "about 10⁻¹² in mass fraction" for 9 and 15 M⊙ non-accreting models. — [arXiv](https://arxiv.org/abs/0807.0573)
  - Ohkubo et al. 2009: X(¹²C) ~ 10⁻¹⁰ at T_c ~ 10⁸ K.
  - Marigo et al. 2001: "Z ≈ X_C ∼ 10⁻¹⁰ – 10⁻⁹ (see Cassisi & Castellani 1993)". Their definition is the level at which "the efficiency of CNO-cycle is sufficient to recover the standard behaviour". — [arXiv](https://arxiv.org/abs/astro-ph/0102253)
  - Marigo et al. 2003: for M > ~20 M⊙, X(CNO) ~ 10⁻¹⁰–10⁻⁹ at the start of H burning; X(CNO) ≈ X(¹⁴N) because ¹²C is immediately processed. — [arXiv](https://arxiv.org/abs/astro-ph/0212057)
  - The values are partly reconcilable: 10⁻¹² is roughly where CNO starts competing, and 10⁻¹⁰–10⁻⁹ is where it is fully established or the star becomes "standard". No paper quantifies this directly.
- **Mass dependence (non-accreting)**:
  - Marigo et al. 2003 report that below about 20 M⊙ the full CNO activation is delayed until after core H burning has started via pp.
  - Ekström 2008 show 9 and 15 M⊙ models arriving on the ZAMS pp-powered and contracting further until enough ³α carbon forms (a "hook" in T_c–ρ_c).
  - Two groups. This matters for low-mass accreting protostars at low Ṁ.
- **Accretion-rate dependence of onset**:
  - Omukai & Palla 2003 report the ZAMS at about 50 M⊙ for Ṁ = ½ and ¼ of fiducial.
  - HO09 report the ZAMS at 50 M⊙ (Z = 0, 10⁻³ M⊙/yr).
  - Hosokawa et al. 2013 report H burning at about 4×10³ M⊙ for supermassive rates.
  - These numbers come from the stellar code, with ³α computed self-consistently.

### Inferences
- Because the ³α rate at T ~ 10⁸ K is very temperature-sensitive, and CNO output scales roughly linearly with X(CNO), an order-of-magnitude change in the threshold abundance probably shifts the onset temperature only slightly (a few per cent). I have not seen this quantified in any paper; it is a physics expectation.
- Low-mass or slowly accreting metal-free protostars, where Marigo/Ekström find pp-powered ZAMS arrival followed by a delayed CNO "hook", are the regime where the H-burning onset definition is most sensitive to ³α carbon. Accreting codes have rarely been run there (Nandal 2024 at 10⁻⁶ M⊙/yr is an exception; I did not extract details).

### Gaps
- No paper varies the ³α rate (for example NACRE against CF88), seeds a small C abundance, or reports the onset mass or time as a function of the carbon threshold, for accreting Pop III protostars.
- Cassisi & Castellani 1993 (ApJS 88, 509, cited by Marigo for the threshold) is **UNVERIFIED** here.

---

## Q4. Is sensitivity to Y (e.g. 0.245–0.25) or to BBN uncertainty explored anywhere?

### Takeaway
Only one explicit Y-sensitivity test was found:
- It is non-accreting (MESA ZAMS, Larkin et al. 2023).
- For Y = 0.24–0.26 it found at most a 0.02 dex shift in ZAMS L and R.
- That shift is within that paper's fit accuracy.

No accreting Pop III protostar study varies Y, D/H, ³He or ⁷Li within BBN uncertainties.

### Cited Findings
- Larkin, Gerasimov & Burgasser 2023, AJ 165, 2, arXiv:2210.09185 (MESA, non-accreting, 1–1000 M⊙):
  - They ran models at 10 and 1000 M⊙ for "a range of Y values from 0.24 to 0.26".
  - "The effect of the chosen Y value was slightly larger [than PMS settings, ≤0.002 dex], reaching 0.02 dex at lower masses".
  - Conclusion: "our results are insensitive to the input parameters within the aforementioned ranges".
  - **single-source**.
  - [arXiv](https://arxiv.org/abs/2210.09185)
- Omukai & Palla 2003 assert that using Y ≳ 0.28 opacities instead of Y ≈ 0.24 "causes no significant error". This is unquantified and **single-source**. — [arXiv](https://arxiv.org/abs/astro-ph/0302345)
- Marigo et al. 2003 note that yields depend on the assumed primordial Yp and that "the usually adopted linear extrapolation down to Z=0 to infer the primordial helium abundance may lead to misleading results". This concerns chemical-evolution use, not structure. — [arXiv](https://arxiv.org/abs/astro-ph/0212057)
- No accreting-model Y comparison was found in the papers checked: OP03, TM04, HO09, HO12, H13, Ohkubo 2009, Lee & Yoon 2016, Haemmerlé 2018, Nandal 2024a/b and 2026, Woods 2017/2021, Sharda 2025. Each adopts a single Y (see Q1). Sources: the arXiv links in Q1.

### Inferences
- Across codes, adopted Y spans 0.23 (Lee & Yoon; Marigo) to 0.25 (MESA). That code-to-code spread (ΔY ≈ 0.02) is about the size of Larkin's whole tested range, and ≫ the BBN/Planck uncertainty on Yp. So inter-code Y differences are likely a larger systematic than BBN uncertainty. Larkin's result suggests that either is ≲0.02 dex in ZAMS L and R. This is an inference that extends a non-accreting test to accreting models.

### Gaps
- No test of Y or D sensitivity in an accreting protostar (radius peak, KH contraction, onset mass).
- I did not re-verify current Yp or D/H central values and errors (Planck 2018; Aver et al.; Cooke et al. 2018). Only Cooke 2018's record was verified.

---

## Q5. What is explicitly flagged as open?

### Takeaway
Explicit open flags concern three things:
- Metallicity beyond primordial (Nandal 2024).
- Non-primordial opacity tables (OP03).
- Fragile convective structure that depends on D abundance (HO09).

None of the papers flags primordial-composition details (Y, D/H, ³He) as an open issue. Their silence, together with the single-source status of the sensitivity results, is itself the gap.

### Cited Findings
- Nandal et al. 2024 (A&A 689): "we have only considered primordial compositions here. Higher metallicities could change the critical accretion rate for dark collapse…"; "the object encounters the GRI before central H burning in the absence of C, N, and O". This links the absence of CNO to the general-relativistic-instability outcome at extreme Ṁ. — [arXiv](https://arxiv.org/abs/2407.06994)
- Omukai & Palla 2003: lack of opacity tables for primordial gas forced the use of Y ≈ 0.28 tables. — [arXiv](https://arxiv.org/abs/astro-ph/0302345)
- Hosokawa & Omukai 2009: "a slight difference in input physics affects the internal structure significantly" (low-Ṁ D-burning convection). — [arXiv](https://arxiv.org/abs/0806.4122)
- Sharda et al. 2025 note that MESA "cannot account for the early phases of stellar evolution", because a hydrostatic non-zero initial mass is required. They start at 1 M⊙ and T_c = 61,500 K, the smallest values that converge. — [arXiv](https://arxiv.org/abs/2501.12734)
- Seed-mass dependence is asserted to be negligible:
  - Lee & Yoon 2016 (0.2 M⊙).
  - Ohkubo 2009 (1.5 M⊙): "the starting point little affects the later evolution".
  - Haemmerlé 2018 and Nandal 2024 (2 or 10 M⊙ seeds): "does not affect the evolution and final fates".
  - These are multi-group assertions.
  - [arXiv](https://arxiv.org/abs/1603.02690); [arXiv](https://arxiv.org/abs/0902.4573); [arXiv](https://arxiv.org/abs/2407.06994)

### Inferences
- What is missing (my synthesis):
  1. An accreting metal-free protostar run with BBN-consistent X, Y, D, ³He set from a single cosmology, compared against the common legacy mixtures.
  2. D on against D off at Z = 0 and low Ṁ.
  3. Onset of CNO burning against ³α rate or carbon threshold.
  4. Any of the above under non-spherical (sheet- or filament-fed) accretion histories.

### Verified citation register (for later use)
| Paper | Journal | arXiv | Group/code | Body read? |
|---|---|---|---|---|
| Stahler, Palla & Salpeter 1986 | ApJ 302, 590 (doi:10.1086/164018) | — | SPS | No (biblio only) |
| Omukai & Palla 2001 | ApJ 561, L55–L58 (doi:10.1086/324410) | — (astro-ph/0109381 is the ApSS 281, 71 proceedings) | Tokyo/Omukai | No |
| Omukai & Palla 2003 | ApJ 589, 677–687 | astro-ph/0302345 | Tokyo/Omukai | Yes |
| Tan & McKee 2004 | ApJ 603, 383–400 | astro-ph/0307414 | Analytic | Yes |
| Hosokawa & Omukai 2009 | ApJ 691, 823–846 | 0806.4122 | Tokyo/Omukai | Yes |
| Hosokawa, Yorke & Omukai 2010 | ApJ 721, 478–492 | — | Tokyo/Omukai | No |
| Ohkubo et al. 2009 | ApJ 706, 1184–1193 | 0902.4573 | Umeda–Nomoto | Yes |
| Hosokawa, Omukai, Yoshida & Yorke 2011 | Science 334, 1250–1253 | 1111.3649 | Tokyo/Omukai | Yes |
| Smith et al. 2012 | MNRAS 424, 457–463 | 1112.4157 | Tokyo/Omukai code | Partial |
| Hosokawa, Omukai & Yorke 2012 | ApJ 756, 93 | 1203.2613 | Tokyo/Omukai | Partial |
| Hosokawa et al. 2013 | ApJ 778, 178 | 1308.4457 | Tokyo/Omukai | Partial |
| Lee & Yoon 2016 | ApJ 820, 135 | 1603.02690 | MESA | Partial |
| Woods et al. 2017 | ApJL 842, L6 | 1703.07480 | KEPLER | Partial |
| Haemmerlé et al. 2018 | MNRAS 474, 2757–2773 | 1705.09301 | GENEC | Yes |
| Woods et al. 2021 | ApJ 915, 110 | 2102.08963 | KEPLER | Partial |
| Murphy et al. 2021 (Grids V, Z = 0) | MNRAS 501, 2745–2763 | 2012.07420 | GENEC | No |
| Larkin, Gerasimov & Burgasser 2023 | AJ 165, 2 | 2210.09185 | MESA | Yes (methods) |
| Nandal et al. 2024a | A&A 685, A159 | 2309.04435 | GENEC | Partial |
| Nandal, Zwick, Whalen et al. 2024 | A&A 689, A351 | 2407.06994 | GENEC | Partial |
| Sharda et al. 2025 | MNRAS 541, L1–L7 | 2501.12734 | MESA + RMHD | Partial |
| Nandal, Topalakis, Tan et al. 2026 | A&A (vol. TBD), doi:10.1051/0004-6361/202556205 | 2507.00870 | GENEC + DM | Partial |
| Topalakis, Nandal & Tan 2025 | journal not verified | 2510.00216 | GENEC + DM | No |
| Nandal & Chon 2025 (metal-enriched SMS) | journal not verified | 2511.08516 | GENEC | No |
| Marigo, Girardi, Chiosi & Wood 2001 | A&A 371, 152–173 | astro-ph/0102253 | Padova | Yes |
| Marigo, Chiosi & Kudritzki 2003 | A&A 399, 617–630 | astro-ph/0212057 | Padova | Partial |
| Ekström et al. 2008 | A&A 489, 685–698 | 0807.0573 | GENEC | Partial |
| Siess, Livio & Lattanzio 2002 | ApJ 570, 329–343 (doi:10.1086/339733) | — | Siess | No |
| Cooke, Pettini & Steidel 2018 | ApJ 855, 102 | — | BBN D/H | No |

UNVERIFIED:
- Ezer & Cameron 1971 (³α origin as cited by HO09).
- Cassisi & Castellani 1993.
- Palla & Stahler 1990/1991.
- Gao & Theuns 2007.
- Klessen & Glover 2023 ARA&A.

### Gaps
- No 2025–2026 paper focused on primordial-composition sensitivity was found (arXiv full-text search was limited to abstract keywords).
