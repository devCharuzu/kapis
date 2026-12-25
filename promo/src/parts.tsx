import React from 'react';
import {Easing, interpolate, useCurrentFrame} from 'remotion';
import {heading} from './theme';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
export const out = Easing.bezier(0.16, 1, 0.3, 1);
export const inOut = Easing.bezier(0.76, 0, 0.24, 1);

/** Eases from one value to another between two video frames. */
export const go = (frame: number, start: number, length: number, from = 0, to = 1, easing: (t: number) => number = out) =>
	interpolate(frame, [start, start + length], [from, to], {...clamp, easing});

/** A line of large type. Each word rises out of its own baseline. */
export const Headline: React.FC<{
	text: string; at?: number; leave?: number; size?: number; color: string; style?: React.CSSProperties;
}> = ({text, at = 0, leave, size = 96, color, style}) => {
	const frame = useCurrentFrame();
	return (
		<div style={{position: 'absolute', left: 0, right: 0, textAlign: 'center', fontFamily: heading, fontWeight: 600, fontSize: size, letterSpacing: '-0.045em', lineHeight: 1.18, color, whiteSpace: 'pre', ...style}}>
			{text.split(' ').map((word, i) => {
				const up = go(frame, at + i * 4, 26, 1, 0);
				const away = leave === undefined ? 0 : go(frame, leave + i * 2, 16, 0, 1, Easing.in(Easing.cubic));
				return (
					<span key={i} style={{display: 'inline-block', overflow: 'hidden', verticalAlign: 'top', padding: '0 0.05em 0.08em', margin: '0 -0.05em'}}>
						<span style={{display: 'inline-block', transform: `translateY(${(up - away) * 112}%)`}}>{word}{'\u00a0'}</span>
					</span>
				);
			})}
		</div>
	);
};

/** The arrow pointer. `pressed` runs from 0 to 1. */
export const Pointer: React.FC<{x: number; y: number; pressed?: number; size?: number}> = ({x, y, pressed = 0, size = 46}) => (
	<svg width={size} height={size * 1.3} viewBox="0 0 20 26" style={{position: 'absolute', left: x, top: y, transform: `scale(${1 - pressed * 0.16})`, transformOrigin: '0 0', filter: 'drop-shadow(0 5px 9px rgba(0,0,0,.35))'}}>
		<path d="M1.2 1.2v18.6l4.6-4.2 3 7 3.5-1.5-3-6.8h6.3z" fill="#111" stroke="#fff" strokeWidth="1.5" strokeLinejoin="round" />
	</svg>
);

/** A new background that opens as a circle from the middle. */
export const Bloom: React.FC<{color: string; at: number; length?: number; x?: number; y?: number}> = ({color, at, length = 24, x = 960, y = 480}) => {
	const frame = useCurrentFrame();
	const r = go(frame, at, length, 0, 1250);
	return frame < at ? null : <div style={{position: 'absolute', inset: 0, background: color, clipPath: `circle(${r}px at ${x}px ${y}px)`}} />;
};
