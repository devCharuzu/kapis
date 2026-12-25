import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {Framed} from '../Framed';
import {all} from '../layout';
import {Headline, go} from '../parts';
import {BEAT, ink, mist} from '../theme';
import {shots} from './Montage';

const extra: Record<string, string> = {
	banig: '#E7DBF3', bintana: '#F3D9CF', inabel: '#DCCBB6', glass: '#8FBCC7', blocks: '#EEEAE2', lace: '#703A48', postcard: '#BFDFF2',
	picnic: '#D5EBC9', bamboo: '#E2E9D2', autumn: '#EEDFC8',
};
const colours: Record<string, string> = {...extra, ...Object.fromEntries(shots.map((s) => [s.id, s.bg]))};
const night = new Set(shots.filter((s) => s.dark).map((s) => s.id));
/** Mixed so that neighbours differ. */
const ids = [
	'banig', 'mercury', 'postcard', 'gilded', 'tide', 'neon', 'bintana', 'candy', 'deco', 'monstera', 'aura', 'jeepney', 'porcelain',
	'nightlight', 'picnic', 'glass', 'parol', 'autumn', 'denim', 'lace', 'frost', 'blocks', 'bamboo', 'bloom', 'stained-glass', 'inabel',
];

/** 26 frames, all at once. */
export const Wall: React.FC = () => {
	const frame = useCurrentFrame();
	const W = 470;
	const H = 318;
	const gap = 26;
	const perRow = 7;
	const dim = go(frame, BEAT * 1.8, 34, 0, 0.8);
	return (
		<AbsoluteFill style={{background: mist, perspective: 1900}}>
			<div style={{position: 'absolute', left: '50%', top: '50%', transformStyle: 'preserve-3d', transform: `scale(${go(frame, 0, 60, 1.5, 1.12)}) rotateX(26deg) rotateZ(-14deg)`}}>
				{[0, 1, 2, 3, 4, 5].map((row) => (
					<div key={row} style={{position: 'absolute', left: (-(W + gap) * perRow) / 2 + (row % 2 ? -1 : 1) * (frame * 1.5 - 170), top: (row - 3) * (H + gap)}}>
						{Array.from({length: perRow}, (_, i) => {
							const id = ids[(row * perRow + i + row * 3) % ids.length];
							return (
								<div key={i} style={{position: 'absolute', left: i * (W + gap), top: 0, width: W, height: H, borderRadius: 28, background: colours[id], overflow: 'hidden'}}>
									<div style={{position: 'absolute', left: W / 2, top: H / 2}}>
										<Framed id={id} win={{w: 440, h: 268}} zoom={0.76} dark={night.has(id)} content={false} />
									</div>
								</div>
							);
						})}
					</div>
				))}
			</div>
			<AbsoluteFill style={{background: mist, opacity: dim}} />
			<Headline text={`${Object.keys(all).length} frames.`} at={BEAT * 2} leave={BEAT * 5 - 8} size={210} color={ink} style={{top: 410}} />
			<Headline text="Or draw your own." at={BEAT * 5 + 2} size={150} color={ink} style={{top: 446}} />
		</AbsoluteFill>
	);
};
