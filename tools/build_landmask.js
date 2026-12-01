// One time build of the dot matrix land mask used by the map renderer.
// Land shapes: Natural Earth 110m via the world-atlas package (public domain).
// Usage: NODE_PATH=<dir with world-atlas, d3-geo, topojson-client> node build_landmask.js OUT.json
const fs = require('fs');
const { geoNaturalEarth1, geoContains } = require('d3-geo');
const { feature } = require('topojson-client');
const topo = JSON.parse(fs.readFileSync(require.resolve('world-atlas/land-110m.json'), 'utf8'));
const land = feature(topo, topo.objects.land);

const W = 1000, H = 520, PAD = 8, STEP = 6, CENTER_LON = 55;
const proj = geoNaturalEarth1().rotate([-CENTER_LON, 0]).fitExtent([[PAD, PAD], [W - PAD, H - PAD]], { type: 'Sphere' });

const rows = [];
for (let gy = 0; gy * STEP < H; gy++) {
  const runs = [];
  let start = null;
  const cols = Math.floor(W / STEP);
  for (let gx = 0; gx <= cols; gx++) {
    const x = gx * STEP + STEP / 2, y = gy * STEP + STEP / 2;
    const ll = proj.invert([x, y]);
    const on = !!ll && ll[1] > -58 && geoContains(land, ll);
    if (on && start === null) start = gx;
    if (!on && start !== null) { runs.push([start, gx - start]); start = null; }
  }
  if (start !== null) runs.push([start, cols + 1 - start]);
  rows.push(runs);
}

const refs = [[55, 25], [-77, 38.9], [10, 51], [103.8, 1.35], [-46.6, -23.5], [139.7, 35.7], [151.2, -33.9], [-122, 37], [2.3, 48.9], [-170, 10]];
const out = {
  width: W, height: H, step: STEP, center_lon: CENTER_LON,
  scale: proj.scale(), translate: proj.translate(),
  source: 'Natural Earth 110m land via world-atlas 2.0.2, projected with d3-geo naturalEarth1',
  rows,
  reference: refs.map(([lon, lat]) => ({ lon, lat, xy: proj([lon, lat]) })),
};
fs.writeFileSync(process.argv[2], JSON.stringify(out));
const dots = rows.reduce((n, r) => n + r.reduce((m, [, l]) => m + l, 0), 0);
console.log('rows', rows.length, 'dots', dots, 'bytes', JSON.stringify(out).length);
