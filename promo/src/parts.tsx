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

/** Uneven, as real typing is. make-sound.py uses the same numbers, so every key is heard as its letter appears. */
const rhythm = [0, 1, -1, 0, 1, 0, -1, 1];
export const keyTime = (i: number, at: number, step: number) => at + i * step + rhythm[i % rhythm.length];

/** Types itself, with a cursor. `mark` puts a highlighter behind one word once it has been typed. */
export const Typed: React.FC<{
	text: string; at: number; step?: number; color: string; caret: string; mark?: {word: string; color: string}; until?: number; style?: React.CSSProperties;
}> = ({text, at, step = 3, color, caret, mark, until = Infinity, style}) => {
	const frame = useCurrentFrame();
	const typed = [...text].filter((_, i) => frame >= keyTime(i, at, step)).length;
	const busy = typed > 0 && typed < text.length;
	const start = mark ? text.indexOf(mark.word) : -1;
	const end = mark ? start + mark.word.length : -1;
	const swipe = mark ? go(frame, keyTime(end, at, step) + 6, 16) : 0;
	const letters = (from: number, to: number) => [...text.slice(from, to)].map((letter, i) => (
		<span key={from + i} style={{visibility: from + i < typed ? 'visible' : 'hidden'}}>{letter}</span>
	));
	const cursor = (
		<span style={{position: 'absolute', width: '0.07em', height: '0.98em', marginLeft: '0.06em', top: '0.12em', borderRadius: 9, background: caret, opacity: frame < until && (busy || Math.floor((frame - at) / 16) % 2 === 0) ? 1 : 0}} />
	);
	const put = (from: number, to: number) => (
		<>
			{letters(from, Math.min(to, Math.max(from, typed)))}
			{typed >= from && (typed < to || (typed === text.length && to === text.length)) ? <span style={{position: 'relative'}}>{cursor}</span> : null}
			{letters(Math.min(to, Math.max(from, typed)), to)}
		</>
	);
	return (
		<div style={{fontFamily: heading, fontWeight: 600, letterSpacing: '-0.045em', lineHeight: 1.18, color, whiteSpace: 'pre', ...style}}>
			{mark ? (
				<>
					{put(0, start)}
					<span style={{position: 'relative', display: 'inline-block'}}>
						<span style={{position: 'absolute', left: '-0.1em', right: '-0.08em', top: '0.13em', bottom: '0.08em', borderRadius: '0.16em', background: mark.color, transform: `scaleX(${swipe})`, transformOrigin: '0 50%'}} />
						<span style={{position: 'relative'}}>{put(start, end)}</span>
					</span>
					{put(end, text.length)}
				</>
			) : put(0, text.length)}
		</div>
	);
};

/** A small push on every beat, so that the picture moves with the music. */
export const pulse = (frame: number, amount = 0.008) => 1 + amount * Math.exp(-(frame % 30) / 7);
