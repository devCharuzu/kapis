import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {Pane} from '../Framed';
import {Headline, go, inOut} from '../parts';
import {BEAT, ink} from '../theme';

/** Every window looks the same. */
export const Same: React.FC = () => {
	const frame = useCurrentFrame();
	const focus = go(frame, BEAT * 6, 54, 0, 1, inOut);
	return (
		<AbsoluteFill style={{background: '#E9EDEE'}}>
			{[-3, -2, -1, 0, 1, 2, 3].map((n) => {
				const rise = go(frame, 6 + Math.abs(n) * 5, 40, 160, 0);
				const seen = go(frame, 6 + Math.abs(n) * 5, 26);
				const drift = (1 - focus) * (60 - frame * 0.34);
				const w = 460 + (n === 0 ? focus * 440 : 0);
				const h = 300 + (n === 0 ? focus * 250 : 0);
				const x = 960 + n * (500 + focus * 420) + drift;
				return (
					<div key={n} style={{position: 'absolute', left: x - w / 2, top: 440 - h / 2 + rise, opacity: seen * (n === 0 ? 1 : 1 - focus)}}>
						<Pane shadow box={{x: 0, y: 0, w, h}} zoom={1 + (n === 0 ? focus * 0.5 : 0)} radius={18} dark={false} content />
					</div>
				);
			})}
			<Headline text="Every window looks the same." at={BEAT * 1} leave={BEAT * 6 + 6} color={ink} style={{top: 800}} />
		</AbsoluteFill>
	);
};
