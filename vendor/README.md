# Library shelf

This folder keeps our own copies of open-source libraries for maps, geometry, tiles, images and
text recognition. Each copy is pinned to one version and fingerprinted. The satnav never has to
fetch them from a public CDN, and it can still work offline in the field.

## What is here

Each library sits in `vendor/<name>/<version>/`. The folder holds only the files a browser needs,
under the same relative paths they have in the npm package, plus the library's licence and the
notices for any code bundled inside it. Whole `node_modules` trees are never copied.

`SHELF.json` lists every library with:
- its version and SPDX licence
- the npm tarball URL and the registry integrity (sha512)
- the sha256 and byte count of every file
- what it does for the satnav
- whether its results are the same on every device
- how to load it, and who uses it

Licence texts that a package left out of its tarball were taken from the project's own repository.
`license_note` in SHELF.json says where each one came from.

## The rule

1. Pinned and fingerprinted. `python3 -I vendor/verify.py` recomputes every sha256. It fails on any
   change, on a missing file, and on any file that SHELF.json does not list.
2. Never edited in place. A new version goes in a new folder beside the old one with its own
   SHELF.json entry. The old folder stays.
3. Fetched as data, never run. Each tarball came from `npm pack <name>@<version> --ignore-scripts`.
   Its sha512 was checked against the registry before it was unpacked into an empty directory.
   No package script was run.
4. Permissive licences only: MIT, ISC, BSD-3-Clause and Apache-2.0. Copyleft libraries (GPL, LGPL,
   AGPL) are not shelved. Model weights and sample imagery are not shelved today.

## How GridAtlas uses it

GridAtlas does not load files from this repository at run time. It copies the exact bytes it needs
into its own tree as new files and records each file's sha256 in the generation's composition.
Before using a file, the page checks it against that sha256. A copy stays the same as the shelf
because its sha256 matches the one in SHELF.json, and GridAtlas's node test checks that.

The first use replaces the three libraries that GridAtlas Walking loads today from
cdn.jsdelivr.net without a pin:
- `proj4/2.23.0/dist/proj4.js`
- `hyparquet/1.35.0/src/*.js`
- `fzstd/0.1.1/esm/index.mjs`

Their licence files travel with them.

To add a library or a version, fetch and check it the same way. Then add its folder and its
SHELF.json entry, and run `verify.py`.

## Larger files later

Model weights, OCR data for more languages and sample tiles may later be too large for this
repository. They would then go into a separate repository whose only job is training material, in
the same `<name>/<version>/` layout with the same kind of SHELF.json. Files over 50 MB would be
release assets, each listed by URL and sha256. The road-data branches named in the CC-001 road
federation manifest are never used for this.
