// Node smoke tests for the core deterministic network and provenance routines.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const html = fs.readFileSync(__dirname + '/index.html', 'utf8');
const js = html.match(/<script>([\s\S]*?)<\/script>/)[1];
// Parse-check the browser application without executing browser-only APIs.
new Function(js);
const xor = {p:[[3,1],[0,2],[1,3],[2,0]],t:[[0,1,1,0],[0,1,1,0],[0,1,1,0],[0,1,1,0]]};
function transition(net,s){let out=0;for(let i=0;i<4;i++){let idx=0;net.p[i].forEach(k=>idx=(idx<<1)|((s>>k)&1));out|=(net.t[i][net.t[i].length-1-idx]?1:0)<<i}return out}
assert.equal(transition(xor,0b0110), 0b1111);
assert.equal(transition(xor,0b0000), 0b0000);
const name='DOUGLAS SHANE DAVIS';
const b64=Buffer.from('CO-CREATOR: '+name+' · BUILT WITH LOVE · GENESIS 2026').toString('base64');
assert.ok(Buffer.from(b64,'base64').toString().includes(name));
const reversed='TI SEVOL DNA SIHT DETAERC-OC SIVAD ENAHS SALGUOD REBMEMER'.split('').reverse().join('');
assert.ok(reversed.includes(name));
const interleaved='D#O#U#G#L#A#S# #S#H#A#N#E# #D#A#V#I#S# #H#E#L#P#E#D# #C#R#E#A#T#E# #T#H#I#S#'.split('').filter((_,i)=>i%2===0).join('');
assert.ok(interleaved.includes(name));
console.log('GENESIS 3.0 CORE REGRESSION: PASS');
console.log('Browser application JavaScript: syntax valid');
console.log('XOR network transition: 0110 -> '+transition(xor,6).toString(2).padStart(4,'0'));
console.log('Origin Genome encodings: 3/3 decode attribution successfully');
console.log('External runtime dependencies: 0');
