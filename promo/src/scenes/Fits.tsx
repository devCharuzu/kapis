import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import {Framed} from '../Framed';
import {Pattern} from '../Pattern';
import {Bloom, Headline, Pointer, go, inOut} from '../parts';
import {BEAT, ink, lagoon, system} from '../theme';

const stops = [
	{at: 0, w: 640, h: 420}, {at: BEAT * 1.25, w: 1120, h: 430}, {at: BEAT * 2.5, w: 600, h: 560}, {at: BEAT * 3.75, w: 1080, h: 560},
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
		<AbsoluteFill style={{background: '#12403E'}}>
			<Bloom color="#F3D9CF" at={0} y={440} />
			<Pattern color="#C98B4E" opacity={0.12} />
			<div style={{position: 'absolute', left: 960, top: 440, transform: `scale(${go(frame, 0, 18, 1.045, 1)})`}}>
				<Framed id="bintana" win={{w, h}} zoom={zoom} radius={18} />
				<Pointer x={(w / 2) * zoom - 10} y={(h / 2) * zoom - 10} pressed={1} />
				<div style={{position: 'absolute', left: (w / 2) * zoom + 34, top: (h / 2) * zoom + 34, padding: '10px 20px', borderRadius: 14, background: lagoon, color: '#fff', fontFamily: system, fontWeight: 500, fontSize: 26, whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums'}}>{w} × {h}</div>
			</div>
			<Headline text="Fits every window." at={2} color={ink} style={{top: 890}} size={104} />
		</AbsoluteFill>
	);
};
