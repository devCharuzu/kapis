import React from 'react';
import {AbsoluteFill, Easing, useCurrentFrame} from 'remotion';
import {Pane} from '../Framed';
import {Pattern} from '../Pattern';
import {Typed, go, inOut} from '../parts';
import {BEAT, ink, lagoon, lamp} from '../theme';

/** Typed out, as on a Mac. make-sound.py uses the same numbers. */
export const LINE = {text: 'Every Mac window looks the same.', at: 24, step: 3.6};

const grey = '#E3E7EB';
const mid = '#CBD2D9';
/** Different apps, all with the same plain edge. */
const inside: React.FC<{w: number; h: number}>[] = [
	// photos
	({w, h}) => <>{Array.from({length: 12}, (_, i) => <div key={i} style={{position: 'absolute', left: 24 + (i % 4) * ((w - 36) / 4), top: 66 + Math.floor(i / 4) * ((h - 80) / 3), width: (w - 84) / 4, height: (h - 110) / 3, borderRadius: 10, background: i % 5 === 2 ? mid : grey}} />)}</>,
	// chat
	({w, h}) => <>{[[0.5, 0], [0.38, 1], [0.6, 0], [0.3, 1], [0.44, 0]].map(([size, mine], i) => <div key={i} style={{position: 'absolute', [mine ? 'right' : 'left']: 26, top: 70 + i * ((h - 90) / 5), width: w * size, height: (h - 130) / 5, borderRadius: 18, background: mine ? mid : grey}} />)}</>,
	// code
	({w, h}) => <>{[0.3, 0.52, 0.44, 0.6, 0.36, 0.5, 0.24, 0.4].map((size, i) => <React.Fragment key={i}><div style={{position: 'absolute', left: 26, top: 72 + i * ((h - 96) / 8), width: 14, height: 10, borderRadius: 5, background: grey}} /><div style={{position: 'absolute', left: 64 + (i % 3) * 26, top: 72 + i * ((h - 96) / 8), width: w * size, height: 10, borderRadius: 5, background: i % 3 === 1 ? mid : grey}} /></React.Fragment>)}</>,
	// chart
	({w, h}) => <>{[0.4, 0.62, 0.5, 0.82, 0.7, 0.95, 0.58].map((size, i) => <div key={i} style={{position: 'absolute', left: 34 + i * ((w - 60) / 7), bottom: 30, width: (w - 130) / 7, height: (h - 120) * size, borderRadius: 9, background: i === 5 ? mid : grey}} />)}</>,
];

const Floating: React.FC<{kind: number; w: number; h: number; lift: number}> = ({kind, w, h, lift}) => {
	const Inside = inside[((kind % inside.length) + inside.length) % inside.length];
	return (
		<div style={{
			position: 'absolute', left: -w / 2, top: -h / 2, width: w, height: h, borderRadius: 22, background: 'linear-gradient(#FFFFFF, #FBFCFC)', overflow: 'hidden',
			boxShadow: `0 ${6 * lift}px ${14 * lift}px rgba(18,48,47,.07), 0 ${34 * lift}px ${70 * lift}px rgba(18,48,47,.15), 0 0 0 1px rgba(18,48,47,.05), inset 0 1px 0 #fff`,
		}}>
			<div style={{position: 'absolute', inset: 0, height: 44, background: '#F3F5F6', borderBottom: '1px solid rgba(18,48,47,.05)'}} />
			{['#FF5F57', '#FEBC2E', '#28C840'].map((c, i) => <div key={c} style={{position: 'absolute', left: 20 + i * 20, top: 16, width: 12, height: 12, borderRadius: '50%', background: c}} />)}
			<Inside w={w} h={h} />
		</div>
	);
};

/** Every Mac window looks the same: a curved wall of them glides past, and the camera picks one. */
export const Same: React.FC = () => {
	const frame = useCurrentFrame();
	const focus = go(frame, BEAT * 5.6, 62, 0, 1, inOut);
	const away = go(frame, BEAT * 5.7, 18, 0, 1, Easing.in(Easing.cubic));
	const enter = go(frame, 0, 80);
	const turn = ((1 - enter) * 38 + 10 - frame * 0.12) * (1 - focus);
	const R = 1650;
	const place = (angle: number, y: number, near: number): React.CSSProperties => ({
		transform: `perspective(1700px) rotateX(${(1 - focus) * (7 - frame * 0.03)}deg) rotateZ(${(1 - focus) * -4}deg) translate3d(0, ${y}px, ${near - R}px) rotateY(${angle}deg) translateZ(${R}px)`,
		zIndex: Math.round(1000 * Math.cos((angle * Math.PI) / 180)),
	});
	const wall = [-1, 0, 1].flatMap((row) => [-3, -2, -1, 0, 1, 2, 3].map((n) => {
		if (row === 0 && n === 0) return null;
		const angle = (n + (row ? 0.5 : 0)) * 24.5 + turn * (row ? -0.8 : 1);
		if (Math.abs(angle) > 84) return null;
		const depth = Math.abs(angle) / 84;
		const late = go(frame, 2 + (Math.abs(n) + Math.abs(row)) * 5, 34);
		const bob = Math.sin(frame / 22 + n * 1.7 + row * 2) * 10;
		// Everything else rushes past as the camera goes in.
		const near = -110 - (1 - late) * 900 + focus * 900;
		return (
			<div key={`${row}${n}`} style={{position: 'absolute', left: 960 - 310, top: 440 - 200, width: 620, height: 400, opacity: late * Math.max(0, 1 - focus * 1.7), filter: depth > 0.3 || focus ? `blur(${(Math.max(0, depth - 0.3) * 8 + focus * 10).toFixed(1)}px)` : undefined, ...place(angle + Math.sign(n || row) * focus * 14, row * 455 + bob, near)}}>
				<div style={{position: 'absolute', left: 310, top: 200}}><Floating kind={n + row * 3 + 20} w={620} h={400} lift={1} /></div>
			</div>
		);
	}));
	const w = 620 + focus * 280;
	const h = 400 + focus * 150;
	return (
		<AbsoluteFill style={{background: 'radial-gradient(1300px 900px at 50% 34%, #F6FAF9, #D5E3E0 60%, #BDD1CD)'}}>
			<Pattern color={ink} opacity={0.085} />
			{wall}
			<div style={{position: 'absolute', left: 960 - w / 2, top: 440 - h / 2, width: w, height: h, opacity: enter, ...place(turn, (1 - focus) * Math.sin(frame / 22) * 10, -60 * (1 - focus))}}>
				<Pane shadow box={{x: 0, y: 0, w, h}} zoom={1.05 + focus * 0.45} radius={18} dark={false} content />
			</div>
			<AbsoluteFill style={{background: 'linear-gradient(transparent 56%, rgba(203,220,216,.97) 77%)', opacity: 1 - focus, zIndex: 2000}} />
			<div style={{position: 'absolute', left: 0, right: 0, top: 832, display: 'flex', justifyContent: 'center', transform: `translateY(${away * 60}px)`, opacity: 1 - away, zIndex: 2001}}>
				<Typed text={LINE.text} at={LINE.at} step={LINE.step} color={ink} caret={lagoon} mark={{word: 'Mac', color: lamp}} style={{fontSize: 108}} />
			</div>
		</AbsoluteFill>
	);
};
