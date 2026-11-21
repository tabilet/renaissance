# M05 actual Enzo sample: limited archive read

The [yt registry](https://raw.githubusercontent.com/yt-project/yt/main/yt/sample_data_registry.json) describes the canonical [Enzo tiny cosmology archive](https://yt-project.org/data/enzo_tiny_cosmology.tar.gz) and its default DD0046 dataset. The host returned HTTP 206 and a Content-Range total of 438,589,126 bytes. The whole archive was **not** downloaded. A 28 MiB range at offset zero was retrieved; only the complete records within the prefix were used. Its distinct SHA-256 is in `enzo-prefix-result.json`; this is **not** the upstream digest of the full archive.

To reproduce from the repository root on a system with Python 3.12 and local HDF5 1.14 or newer:

    curl --fail --silent --show-error --location --range 0-29360127 \
      --max-filesize 29360128 --max-time 30 \
      https://yt-project.org/data/enzo_tiny_cosmology.tar.gz -o /tmp/enzo-prefix.tar.gz
    python -B experiments/m05/enzo_prefix_inventory.py /tmp/enzo-prefix.tar.gz

The local reader opens the compressed prefix in tar stream mode, whitelists exact members, and writes the selected HDF5 members individually to expiring temporary storage. It does not extract an archive tree, read other paths, or request network access. A truncated archive stop is expected. It matches CPU filenames referenced by each text hierarchy to opened files, lists field names, and reads **actual finite values** for gas density, three velocity components and temperature in the first available 16×32×32 gas grid in each of eight chunks. This is a sample grid read, not a demonstration that every AMR cell can be integrated, nor that a diagnostic has been applied.

| Dump | Current redshift from file | Grid references | CPU files read |
|---|---:|---:|---:|
| DD0015 | 1.44005 | 86 | 2/2 |
| DD0020 | 0.98870 | 105 | 2/2 |
| DD0025 | 0.68425 | 132 | 2/2 |
| DD0030 | 0.45966 | 143 | 2/2 |

`ComovingCoordinates=1` and `MultiSpecies=0` in the four parameter files. The physical unit/velocity convention was not applied or audited here; ranges in the JSON are file-native values. The file lists include DM density and a particle creation-time field but no explicit H₂ field. No particle births were decoded, no matching cold core or birth label was established, and no halo map or pre-outcome geometry run was performed. The run *began* at z=50; the read snapshots are late-time, at z≤1.45. This passes as a **real AMR file ingestion fixture only** and does not satisfy the primordial-core data gate.

## Early science candidates

- [Rarepeak_LWB](https://rensimlab.github.io/simulations/rarepeak_lwb.html) lists full outputs at z=24, 20 and 18.5, but the first alone is 103 GB. The Girder root HEAD returned 503 from this environment and the web probe for the small z=24 ASCII halo catalogue returned 502. These are access observations, not claims that the underlying project is gone. The documented [hosted notebook](https://rensimlab.github.io/user_guide.html) requires an account; this test did not create one or launch a session. Linked catalogue alone would not supply the gas arrays.
- [Hirano et al. (2026)](https://arxiv.org/html/2602.20690v2#S2) and [MEGATRON](https://arxiv.org/html/2510.06853v2) offer underlying data upon reasonable request. Prethreshold raw output with suitable controls is unverified. [THESAN-ZOOM](https://www.thesan-project.com/thesan-zoom/data.html) still lists its snapshot release as forthcoming. None was contacted.
- [Public base THESAN](https://www.thesan-project.com/thesan/data.html) documents raw velocity/density and stellar birth fields plus position hashes, a distinct route for later resolved halos. It is not evidence of adequate early minihalo coverage or labels.
