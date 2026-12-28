/* node build.mjs : bundles the app into ../repo and stamps versions */
import esbuild from 'esbuild'; import fs from 'fs'; import crypto from 'crypto';
const R = process.env.OUT || '../../', h = b => crypto.createHash('sha1').update(b).digest('hex').slice(0, 10);
const d = crypto.createHash('sha1'); for (const q of ['full', 'lite']) for (const f of fs.readdirSync(R + 'data/' + q).sort()) d.update(fs.readFileSync(`${R}data/${q}/${f}`)); const D = d.digest('hex').slice(0, 10);
const J = JSON.parse(fs.readFileSync(R + 'data/atlas.json')); J.v = D; fs.writeFileSync(R + 'data/atlas.json', JSON.stringify(J));
const js = (await esbuild.build({entryPoints: ['app.js'], bundle: true, minify: true, format: 'iife', target: ['es2021', 'safari16.4'], write: false, legalComments: 'none'})).outputFiles[0].text;
const css = (await esbuild.transform(fs.readFileSync('style.css', 'utf8'), {loader: 'css', minify: true})).code, html = fs.readFileSync('index.html', 'utf8'), sw = fs.readFileSync('sw.js', 'utf8');
const V = h(js + css + html + sw + fs.readFileSync(R + 'data/atlas.json')), st = s => s.replaceAll('__V__', V).replaceAll('__D__', D);
fs.writeFileSync(R + 'app.js', '/* three.js and meshoptimizer: MIT licence. See LICENSES.md */\n' + st(js)); fs.writeFileSync(R + 'style.css', css); fs.writeFileSync(R + 'index.html', st(html));
fs.writeFileSync(R + 'sw.js', st(sw).replace('__SHELL__', JSON.stringify(['./', 'app.js?v=' + V, 'style.css?v=' + V, 'data/atlas.json?v=' + V, 'fonts/geist-latin-wght-normal.woff2', 'fonts/geist-latin-ext-wght-normal.woff2', 'icon.svg', 'icon-192.png', 'manifest.json'])));
console.log('app', V, 'data', D);
