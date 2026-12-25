import React from 'react';
import {AbsoluteFill, Easing, useCurrentFrame} from 'remotion';
import {Framed} from '../Framed';
import {all} from '../layout';
import {Pattern} from '../Pattern';
import {Headline, go, pulse} from '../parts';
import {BEAT, heading, ink, lamp, mist} from '../theme';

const colours: Record<string, string> = {
	banig: '#E7DBF3', bintana: '#F3D9CF', parol: '#151C3A', jeepney: '#FFE3A6', inabel: '#DCCBB6', mercury: '#1B1D25', glass: '#8FBCC7', neon: '#130F22',
	aura: '#14141C', blocks: '#EEEAE2', denim: '#F0E0C6', gilded: '#33201F', lace: '#703A48', deco: '#D9C8A8', porcelain: '#A9C1DD', 'stained-glass': '#E4DFEE',
	bloom: '#DCEBFF', postcard: '#BFDFF2', nightlight: '#0E1230', picnic: '#D5EBC9', candy: '#CDEFF3', monstera: '#E6EFD8', bamboo: '#E2E9D2', tide: '#C5E3EA',
	frost: '#1E3A66', autumn: '#EEDFC8',
};
const night = new Set(['parol', 'mercury', 'neon', 'aura', 'nightlight', 'frost']);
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
			<Pattern color={ink} opacity={0.06 * Math.min(1, dim * 1.3)} />
			<Headline text={`${Object.keys(all).length} frames.`} at={BEAT * 2} leave={BEAT * 5 - 17} size={220} color={ink} style={{top: 402}} />
			<div style={{position: 'absolute', left: 0, right: 0, top: 372, display: 'flex', justifyContent: 'center', transform: `scale(${pulse(frame, 0.02)})`}}>
				<div style={{position: 'relative', transform: `scale(${go(frame, BEAT * 5, 20, 0.4, 1, Easing.out(Easing.back(1.7)))}) rotate(${go(frame, BEAT * 5, 24, -9, -2.5)}deg)`, opacity: go(frame, BEAT * 5, 5), fontFamily: heading, fontWeight: 600, fontSize: 250, letterSpacing: '-0.05em', lineHeight: 1.16, padding: '0 0.24em 0.04em', borderRadius: 56, background: lamp, color: ink, boxShadow: '0 40px 90px rgba(18,64,62,.22)'}}>
					All free.
				</div>
			</div>
		</AbsoluteFill>
	);
};
