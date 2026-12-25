// Gathers what the video needs into public/: the real frames, the brand drawings and one file with every frame.json.
import {cpSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync, existsSync} from 'node:fs';

const sound = existsSync('public/sound.wav') ? readFileSync('public/sound.wav') : null;
rmSync('public', {recursive: true, force: true});
mkdirSync('public');
if (sound) writeFileSync('public/sound.wav', sound);
cpSync('../Frames', 'public/frames', {recursive: true});
cpSync('../Brand/wordmark.svg', 'public/wordmark.svg');
const packs = {};
for (const id of readdirSync('../Frames')) {
	if (id.endsWith('.md')) continue;
	packs[id] = JSON.parse(readFileSync(`../Frames/${id}/frame.json`, 'utf8'));
}
writeFileSync('src/packs.json', JSON.stringify(packs));
console.log(Object.keys(packs).length, 'frames ready');
