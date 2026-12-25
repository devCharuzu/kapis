import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import {Framed} from '../Framed';
import {Bloom, Headline, Pointer, go, inOut} from '../parts';
import {BEAT, ink} from '../theme';

const stops = [
	{at: 0, w: 620, h: 420}, {at: BEAT * 2, w: 1080, h: 420}, {at: BEAT * 4, w: 560, h: 560}, {at: BEAT * 6, w: 1160, h: 570}, {at: BEAT * 7.4, w: 860, h: 500},
];

/** Fits every window. A corner is dragged, and the pattern refits as it moves. */
export const Fits: React.FC = () => {
	const frame = useCurrentFrame();
	const at = stops.map((s) => s.at);
	const ease = {easing: inOut, extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
	const w = Math.round(interpolate(frame, at, stops.map((s) => s.w), ease));
	const h = Math.round(interpolate(frame, at, stops.map((s) => s.h), ease));
	const zoom = 1.16;
	return (
		<AbsoluteFill style={{background: '#0E1230'}}>
			<Bloom color="#F3D9CF" at={0} y={440} />
			<div style={{position: 'absolute', left: 960, top: 440, transform: `scale(${go(frame, 0, 18, 1.045, 1)})`}}>
				<Framed id="bintana" win={{w, h}} zoom={zoom} radius={18} />
				<Pointer x={(w / 2) * zoom - 10} y={(h / 2) * zoom - 10} pressed={1} />
			</div>
			<Headline text="Fits every window." at={8} leave={BEAT * 7.4} color={ink} style={{top: 890}} size={100} />
		</AbsoluteFill>
	);
};
