#!/usr/bin/env node
'use strict';
// Genesis 3.0 defensive port inventory: loopback only, bounded, connect-only.
// No payloads, exploitation, authentication attempts, or public-host scanning.
const net = require('node:net');
const host = process.argv[2] || '127.0.0.1';
const raw = (process.argv[3] || '3000,5000,5173,8000,8080,8545,9000').split(',');
const ports = [...new Set(raw.map(x => Number(x.trim())))];
const allowed = new Set(['127.0.0.1', 'localhost', '::1']);
if (!allowed.has(host)) { console.error('REFUSED: this utility only accepts 127.0.0.1, localhost, or ::1.'); process.exit(2); }
if (!ports.length || ports.length > 64 || ports.some(p => !Number.isInteger(p) || p < 1 || p > 65535)) { console.error('REFUSED: supply 1–64 valid TCP ports.'); process.exit(2); }
const timeoutMs = 700;
function probe(port) { return new Promise(resolve => { const socket = net.createConnection({host, port}); let done = false; const finish = result => { if (done) return; done = true; socket.destroy(); resolve({port, ...result}); }; socket.setTimeout(timeoutMs); socket.once('connect', () => finish({state:'open'})); socket.once('timeout', () => finish({state:'filtered-or-timeout'})); socket.once('error', e => finish({state:e.code === 'ECONNREFUSED' ? 'closed' : 'error', code:e.code || 'UNKNOWN'})); }); }
(async () => { console.log(`GENESIS LOCAL SERVICE INVENTORY · ${host}`); console.log('Mode: TCP connect-only; no exploitation; maximum 64 ports.'); for (const port of ports) { const r = await probe(port); console.log(`${String(r.port).padStart(5)}  ${r.state}${r.code ? ` (${r.code})` : ''}`); } console.log('Assessment complete. Verify findings against your service inventory.'); })().catch(e => { console.error(e.message); process.exitCode = 1; });
