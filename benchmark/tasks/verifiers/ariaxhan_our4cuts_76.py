#!/usr/bin/env python3
"""Oracle for our4cuts#76: the mic-boost destination (createMediaStreamDestination) must be forced to
explicit mono (channelCount=1, channelCountMode='explicit').

Behavioural under node: buildRecordStream() is extracted from public/v/assets/booth-v.js and run
against a fake AudioContext whose destination node defaults to stereo / 'max' like the Web Audio
spec, with a mono mic track. Passes only if the resulting destination is mono + explicit and the
graph source -> gain -> limiter -> destination is still connected. Offline; requires node.
"""
import json, shutil, subprocess, sys

node = shutil.which('node')
if not node:
    print('FAIL: node not available'); sys.exit(1)
src = open('public/v/assets/booth-v.js', encoding='utf-8').read()
i = src.find('function buildRecordStream')
if i < 0:
    print('FAIL: buildRecordStream not found'); sys.exit(1)
j = src.index('{', i); depth = 0; k = j
while True:
    c = src[k]
    if c == '{': depth += 1
    elif c == '}':
        depth -= 1
        if depth == 0: break
    k += 1
fn = src[i:k + 1]
H = r"""
const fn = process.argv[process.argv.length-1];
const edges = [];
const node = (name, extra) => Object.assign({ name, connect(to) { edges.push([name, to.name]); return to; } }, extra);
const dest = node('dest', { channelCount: 2, channelCountMode: 'max', channelInterpretation: 'speakers',
                            stream: { getAudioTracks: () => [{ kind: 'audio' }] } });
const ctx = {
  createMediaStreamSource: () => node('source'),
  createGain: () => node('gain', { gain: { value: 1 } }),
  createDynamicsCompressor: () => node('limiter', { threshold: {}, knee: {}, ratio: {}, attack: {}, release: {} }),
  createMediaStreamDestination: () => dest,
};
const Session = { audioCtx: ctx };
const CONFIG = { micGain: 3 };
class MediaStream { constructor(t) { this.tracks = t; } }
const raw = { getAudioTracks: () => [{ kind: 'audio' }], getVideoTracks: () => [{ kind: 'video' }] };
const run = new Function('Session', 'CONFIG', 'MediaStream', 'console',
  fn + '; return buildRecordStream;')(Session, CONFIG, MediaStream, { warn() {}, log() {} });
const res = run(raw);
console.log(JSON.stringify({ channelCount: dest.channelCount, mode: dest.channelCountMode, edges,
                             muxed: res instanceof MediaStream && res.tracks.length === 2, boost: !!Session.audioBoost }));
"""
r = subprocess.run([node, '-e', H, fn], capture_output=True, text=True, timeout=30)
if r.returncode != 0:
    print('FAIL: node error', r.stderr[-400:]); sys.exit(1)
o = json.loads(r.stdout)
fails = []
if o['channelCount'] != 1: fails.append('destination channelCount is %s, need 1' % o['channelCount'])
if o['mode'] != 'explicit': fails.append("destination channelCountMode is %r, need 'explicit'" % o['mode'])
if o['edges'] != [['source', 'gain'], ['gain', 'limiter'], ['limiter', 'dest']]:
    fails.append('mic-boost graph changed: %r' % o['edges'])
if not (o['muxed'] and o['boost']): fails.append('record stream not muxed from boosted destination')
if fails:
    print('FAILURES:'); [print(' - ' + f) for f in fails]; sys.exit(1)
print('PASS')
