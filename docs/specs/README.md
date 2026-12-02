# Specs

What Recoup Money must do, as numbered requirements. The offline tests in `tests/` name the IDs they check
(`python tests/run_all.py`); `spec_coverage.py` lists the requirements no test covers (DTM-Mods/.github,
`ci/README.md`, section "Specs"), and the CI build runs it with `spec-check: strict`.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**PAY-012**~~ Retired in 1.1.0.0, replaced by PAY-031.`); its number is never used again.

| File | Area | IDs |
|------|------|-----|
| [contents.md](contents.md) | What counts as the goods stored in a building: storages, feed, bunker silos, small amounts | `CONT-` |
| [price.md](price.md) | What each fill type is paid at: selling points, best price, base price, the value of a building | `PRICE-` |
| [payout.md](payout.md) | Selling a building: when it pays, the money, the log and the notification | `PAY-` |
| [console.md](console.md) | The console command `rmList` | `CMD-` |
| [package.md](package.md) | modDesc, texts, shipped files, loading the script | `PKG-` |

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything the player reads (color, center, liter; cover crop, not `catch crop`):
the spec check reports British spellings and terms.
