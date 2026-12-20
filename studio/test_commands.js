// Tests the studio's voice command parser (bugs 10-13). It runs the real parseCommand from index.html.
// Run: node studio/test_commands.js
const fs = require('fs'), path = require('path');
const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const a = html.indexOf('// ----- COMMAND PARSER'), b = html.indexOf('// ----- END COMMAND PARSER');
if (a < 0 || b < 0) { console.log('FAIL: parser markers not found in index.html'); process.exit(1); }
const parseCommand = new Function(html.slice(a, b) + '\nreturn parseCommand;')();
const show = r => r.cmd === 'goto' ? `${Math.floor(r.s / 60)}:${String(r.s % 60).padStart(2, '0')}` : r.cmd === 'clip' ? `clip ${r.n}` :
  ({play:'play', pause:'pause', nextclip:'next clip', prevclip:'previous clip', send:'send', note:'NOTE', start:'start', undo:'undo', read:'read', voiceoff:'voice off', none:'nothing'})[r.cmd];
const cases = [
  // the phrases from the bug list
  ['play', 'play'], ['pause', 'pause'], ['go to 38', '0:38'], ['go to one twenty', '1:20'], ['clip 3', 'clip 3'], ['next clip', 'next clip'],
  ['send my notes', 'send'], ["that's it", 'send'],
  ['go ahead and cut the intro', 'NOTE'], ['go ahead and trim 3 seconds', 'NOTE'], ['beginning needs to be shorter', 'NOTE'], ['clip 3 is too long', 'NOTE'],
  ['restart the song later', 'NOTE'], ["the end, that's it, too loud", 'NOTE'],
  // more of the same kind
  ['Go to 38 seconds.', '0:38'], ['jump to 1:20', '1:20'], ['go to a minute twenty', '1:20'], ['go to one minute twenty', '1:20'], ['go to two oh five', '2:05'],
  ['go to twenty five', '0:25'], ['go to 1 20', '1:20'], ['skip to 12', '0:12'], ['Okay, go to 38 please', '0:38'],
  ['show clip four', 'clip 4'], ['clip number 2', 'clip 2'], ['previous clip', 'previous clip'], ['go back a clip', 'previous clip'],
  ['next clip should be slower', 'NOTE'], ['play the music louder', 'NOTE'], ['stop the music at the end', 'NOTE'],
  ["That's it, make the next version.", 'send'], ['okay go ahead', 'send'], ["I'm done", 'send'], ['make the next version please', 'send'],
  ['go ahead', 'send'], ['send it', 'send'], ['back to the start', 'start'], ['restart', 'start'], ['from the top', 'start'],
  ['undo', 'undo'], ['read my notes', 'read'], ['voice off', 'voice off'], ['go to the next clip', 'next clip'],
  ['go to the part where he lands it', 'NOTE'], ['the music at the end, that\u2019s it, too loud', 'NOTE'], ['', 'nothing'],
];
let bad = 0;
for (const [say, want] of cases) { const got = show(parseCommand(say)); const ok = got === want; if (!ok) bad++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  "${say}" -> ${got}${ok ? '' : `  (wanted ${want})`}`); }
console.log(bad ? `\n${bad} FAILED of ${cases.length}` : `\nALL ${cases.length} PASSED`); process.exit(bad ? 1 : 0);
