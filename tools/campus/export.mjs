// Export and verify each parcel independently with Sculta 0.4.6.
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { loadSculta } from 'sculta-3d';

const [sourceArg, outputArg, ...filter] = process.argv.slice(2);
if (!sourceArg || !outputArg) throw Error('Usage: node tools/campus/export.mjs SOURCE_DIR OUTPUT_DIR [PARCEL ...]');
const source = resolve(sourceArg), output = resolve(outputArg);
const engine = await loadSculta();
const metadata = JSON.parse(readFileSync(resolve(source, 'parcels.json'), 'utf8'));
const sha = b => createHash('sha256').update(b).digest('hex');
const instance = /^inst\((.*),at=\[(.*)\],group="(.*)",name="i(\d+)"\)$/;
const part = /^p(\d+) = /;
mkdirSync(output, { recursive: true });

function strict(lines, parcel) {
 const session = engine.createSession();
 const reports = [];
 // The bounded batches also keep Sculta's diagnostics available on large parcels.
 for (let i = 0; i < lines.length; i += 650) {
  const ob = session.eval(lines.slice(i, i + 650).join('\n'), { strict: true, dialect: 'pipe' });
  if (!ob.ok) throw Error(parcel + '\n' + ob.text.slice(-3500));
  reports.push(ob.text);
 }
 return { session, report: reports.join('\n') };
}

for (const parcel of filter.length ? filter : metadata.parcels) {
 if (!metadata.parcels.includes(parcel)) throw Error('Unknown parcel ' + parcel);
 const src = readFileSync(resolve(source, parcel + '.sculta'));
 const lines = src.toString('utf8').trim().split(/\r?\n/);
 const proof = [lines[0]];
 let entityCount = 0;
 const expected = new Set();
 for (const line of lines.slice(1)) {
  const i = line.match(instance), p = line.match(part);
  if (!(i || p)) throw Error('Unexpected Sculta declaration: ' + line.slice(0, 100));
  const id = i ? i[4] : p[1];
  if (expected.has(id)) throw Error('Duplicate part: ' + id);
  expected.add(id);
  if (i) {
   const locations = i[2].match(/\([^()]+\)/g);
   if (!locations?.length) throw Error('Empty instances: ' + id);
   proof.push('p' + id + ' = ' + i[1] + ' | move' + locations[0] + ' | group("' + i[3] + '")');
   entityCount += locations.length;
  } else {
   proof.push(line);
   entityCount++;
  }
 }
 const proofResult = strict(proof, parcel + ' prototypes');
 const verified = proofResult.report;
 proofResult.session.free();
 for (const mt of verified.matchAll(/^- p(\d+): .*?WT=ok NM=0 B=0 /gm)) expected.delete(mt[1]);
 if (expected.size) throw Error(parcel + ': failed topology proof for ' + [...expected].join(', '));
 const { session } = strict(lines, parcel);
 const buffer = Buffer.from(session.exportSceneBytes('glb'));
 const scene = JSON.parse(buffer.subarray(20, 20 + buffer.readUInt32LE(12)).toString('utf8'));
 if (buffer.readUInt32LE(4) !== 2 || buffer.readUInt32LE(8) !== buffer.length ||
     scene.nodes.filter(n => n.mesh !== undefined).length !== entityCount) throw Error('Invalid GLB: ' + parcel);
 const findingCounts = {};
 for (const { code } of session.lint({ includeRawBox: false }).findings)
  findingCounts[code] = (findingCounts[code] || 0) + 1;
 const check = { parcel, entities: entityCount, prototypes: proof.length - 1, sha256: sha(buffer),
  sourceSHA256: sha(src), strict: true, WT: 'ok', NM: 0, B: 0, lint: findingCounts };
 writeFileSync(resolve(output, parcel + '.glb'), buffer);
 writeFileSync(resolve(output, parcel + '.json'), JSON.stringify(check, null, 2) + '\n');
 const view = parcel === 'office' ? 'back' : 'iso';
 writeFileSync(resolve(output, parcel + '.png'), session.exportScenePngBytes(1040, view));
 session.free();
 console.log(parcel, entityCount, proof.length - 1, buffer.length, JSON.stringify(findingCounts));
}
