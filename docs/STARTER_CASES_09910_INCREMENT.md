# Starter cases for every assessment route — application 0.99.10

Application **0.99.10**, engine 0.49.0 (unchanged), schema 13, coverage inventory 2.0.7 (unchanged). Seventh increment of
[COVERAGE_INTEGRATION_PLAN.md](COVERAGE_INTEGRATION_PLAN.md) (Codex coverage audit gap 4). Implementation verification by the implementing
author, not independent review. **The cases and their expected results are illustrative and are for PE review; none is a published benchmark.**

## What changed

- **Starter cases (EDR-H49).** The demo workspace seed gains the project "Starter cases · coverage integration (illustrative, for PE review)"
  with one case per assessment route that had no guided sample at 0.99.9 (32 cases, SC-01 to SC-32). The sample builder turns each into a
  guided sample a user completes from a blank start; every one of the 50 named stress-intensity solutions now has a guided sample (matrix
  50 / 0 / 50). Inputs are illustrative and stated as such in each case's basis (no stress analysis, test data or inspection record); the
  residual stress is a stated uniform 5 ksi.
- **Defects the starter cases exposed, fixed.** The sample replay found three gaps on the new routes: the sample fill did not know the `hole`
  and `arbitrary` blocks; the sample builder dropped nested-list values (the σ(x) points); applying the circumferential through-wall route set
  the crack surface to undefined. It also found an older defect: the "no primary stress entered" check looked only at membrane and bending
  stress, so a plate (or other block) under a stress polynomial never completed its Loads step. All four are fixed. The sample builder also
  no longer withholds the outside-surface longitudinal route (0.99.5) and keeps the Example 9.5 pressure-bending simplification to finite
  cracks. The PostgreSQL copy test now ignores a rendered report's generation minute; with the larger seed the SQLite and PostgreSQL renders
  could straddle a minute boundary.

## The 32 starter cases (expected results for PE review)

| Code | Case | Route | Lr | Kr (base, edge) | FAD status |
|---|---|---|---|---|---|
| SC-01 | Infinite-length longitudinal surface crack in a cylinder (pressure) | cyl_long_surface | 0.5447 | 0.4502 | within envelope |
| SC-02 | Infinite-length longitudinal surface crack in a cylinder (stress polynomial) | cyl_long_surface | 0.7594 | 0.9107 | outside envelope |
| SC-03 | Circumferential surface crack in a cylinder (pressure) | cyl_circ_surface | 0.3424 | 0.2462, 0.0851 | within envelope |
| SC-04 | 360° circumferential surface crack under an axial stress distribution | cyl_circ_surface | 0.4023 | 0.2814 | within envelope |
| SC-05 | Circumferential through-wall crack in a cylinder (pressure) | cyl_circ_through | 0.5466 | 0.9627, 1.1171 | outside envelope |
| SC-06 | Circumferential through-wall crack under pressure and bending | cyl_circ_through | 0.5584 | 0.9751, 1.1329 | outside envelope |
| SC-07 | Through-wall crack at the edge of a hole in a plate | hole_kphtc1 | 0.6190 | 0.8047 | within envelope |
| SC-08 | Two through-wall cracks at a hole in a plate | hole_kphtc2 | 0.7895 | 0.8969 | outside envelope |
| SC-09 | Surface crack in the bore of a hole | hole_kphsc1 | 0.4807 | 0.8072, 0.4052 | within envelope |
| SC-10 | Corner crack at a hole in a plate | hole_kphsc2 | 0.5193 | 0.8668, 0.5092 | within envelope |
| SC-11 | Semi-elliptical surface crack in a plate (stress distribution) | plt_surface | 0.3842 | 0.3105, 0.1764 | within envelope |
| SC-12 | Infinite-length surface crack in a plate | plt_surface_infinite | 0.5426 | 0.4240 | within envelope |
| SC-13 | Embedded elliptical flaw in a plate (stress distribution) | plt_embedded | 0.3256 | 0.1785, 0.0880 | within envelope |
| SC-14 | Infinite-length embedded flaw in a plate | plt_embedded | 0.4050 | 0.1912 | within envelope |
| SC-15 | Embedded elliptical longitudinal flaw in a cylinder | cyl_embedded | 0.3421 | 0.1843, 0.0917 | within envelope |
| SC-16 | Infinite-length embedded longitudinal flaw in a cylinder | cyl_embedded | 0.4160 | 0.1971 | within envelope |
| SC-17 | Embedded elliptical circumferential flaw in a cylinder | cyl_embedded | 0.3421 | 0.1843, 0.0917 | within envelope |
| SC-18 | Embedded elliptical flaw in a spherical shell | sph_embedded | 0.3421 | 0.1843, 0.0917 | within envelope |
| SC-19 | 360° embedded flaw in a spherical shell | sph_embedded | 0.4160 | 0.1971 | within envelope |
| SC-20 | Surface crack in a spherical shell (stress distribution) | sph_surface | 0.2266 | 0.2698, 0.1446 | within envelope |
| SC-21 | 360° circumferential crack in a spherical shell (pressure) | sph_surface | 0.1967 | 0.2483 | within envelope |
| SC-22 | 360° circumferential crack in a spherical shell (stress distribution) | sph_surface | 0.2819 | 0.3126 | within envelope |
| SC-23 | Semi-circular surface crack in a round bar | bar_semi_circular | 0.4105 | 0.4273 | within envelope |
| SC-24 | 360° circumferential crack in a round bar | bar_360 | 0.5046 | 0.5030 | within envelope |
| SC-25 | Semi-elliptical surface crack in a plate under an arbitrary stress distribution | plt_surface_arbitrary | 0.3583 | 0.3147, 0.1922 | within envelope |
| SC-26 | Infinite-length surface crack in a plate under an arbitrary stress distribution | plt_surface_infinite_arbitrary | 0.5119 | 0.4324 | within envelope |
| SC-27 | Longitudinal surface crack in a cylinder under an arbitrary stress distribution | cyl_long_surface_arbitrary | 0.2855 | 0.3003, 0.1128 | within envelope |
| SC-28 | Infinite-length longitudinal crack in a cylinder under an arbitrary stress distribution | cyl_long_surface_arbitrary | 0.3472 | 0.3520 | within envelope |
| SC-29 | Circumferential surface crack in a cylinder under an arbitrary stress distribution | cyl_circ_surface_arbitrary | 0.3944 | 0.3031, 0.1133 | within envelope |
| SC-30 | 360° circumferential crack in a cylinder under an arbitrary stress distribution | cyl_circ_surface_arbitrary | 0.4540 | 0.3456 | within envelope |
| SC-31 | Surface crack in a spherical shell under an arbitrary stress distribution | sph_surface_arbitrary | 0.2771 | 0.3323, 0.1904 | within envelope |
| SC-32 | 360° crack in a spherical shell under an arbitrary stress distribution | sph_surface_arbitrary | 0.3472 | 0.3877 | within envelope |

The through-wall and some other cases fall outside the envelope with the illustrative inputs; that is a property of the inputs, kept so that
the reviewers see both outcomes.

## Verification

Every sample built from scratch reproduces its demo record exactly (Lr and Kr); `tests/browser/samples.spec.cjs` completes all 55 samples from a
blank start in the browser and each run matches its sample; `tests/test_development.py` pins the new project (32 drafts, 32 runs); the matrix
test pins 50 routes with a sample. Manifest `docs/evidence/startercases-09910.json`: Python on SQLite and local PostgreSQL, JavaScript units,
API contracts and the full browser suite. Register row EDR-H49.

## Next

0.99.11: the 9F.5 growth laws in the fatigue and remaining-life forms; then PE review of the starter cases.
