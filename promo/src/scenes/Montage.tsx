import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {Framed} from '../Framed';
import {all} from '../layout';
import {Bloom, go} from '../parts';
import {BEAT, body, heading, ink} from '../theme';

type Shot = {id: string; bg: string; dark?: boolean; w: number; h: number};
/** One frame on every beat. The window changes shape too, and each frame refits itself. */
export const shots: Shot[] = [
	{id: 'mercury', bg: '#1B1D25', dark: true, w: 700, h: 400},
	{id: 'bloom', bg: '#DCEBFF', w: 600, h: 400},
	{id: 'gilded', bg: '#33201F', w: 700, h: 380},
	{id: 'aura', bg: '#14141C', dark: true, w: 780, h: 430},
	{id: 'parol', bg: '#151C3A', dark: true, w: 660, h: 390},
	{id: 'denim', bg: '#F0E0C6', w: 740, h: 410},
	{id: 'monstera', bg: '#E6EFD8', w: 620, h: 400},
	{id: 'neon', bg: '#130F22', dark: true, w: 760, h: 400},
	{id: 'porcelain', bg: '#A9C1DD', w: 640, h: 410},
	{id: 'candy', bg: '#CDEFF3', w: 720, h: 390},
	{id: 'deco', bg: '#D9C8A8', w: 680, h: 410},
	{id: 'tide', bg: '#C5E3EA', w: 740, h: 380},
	{id: 'jeepney', bg: '#FFE3A6', w: 640, h: 400},
	{id: 'stained-glass', bg: '#E4DFEE', w: 740, h: 400},
	{id: 'frost', bg: '#1E3A66', dark: true, w: 660, h: 390},
	{id: 'nightlight', bg: '#0E1230', dark: true, w: 760, h: 420},
];

export const Montage: React.FC = () => {
	const frame = useCurrentFrame();
	const i = Math.min(Math.floor(frame / BEAT), shots.length - 1);
	const local = frame - i * BEAT;
	const shot = shots[i];
	const before = shots[i - 1] ?? {w: 600, h: 367, bg: '#E7DBF3'};
	const settle = go(local, 0, 20);
	const win = {w: Math.round(before.w + (shot.w - before.w) * settle), h: Math.round(before.h + (shot.h - before.h) * settle)};
	const color = shot.dark || shot.id === 'gilded' ? '#FFFFFF' : ink;
	return (
		<AbsoluteFill style={{background: before.bg}}>
			<AbsoluteFill><BloomLocal key={i} color={shot.bg} start={i * BEAT} /></AbsoluteFill>
			<div style={{position: 'absolute', left: 960, top: 446, transform: `scale(${go(local, 0, 18, 1.045, 1)})`}}>
				<Framed id={shot.id} win={win} zoom={1.45} dark={shot.dark} radius={18} />
			</div>
			<div style={{position: 'absolute', left: 120, right: 120, bottom: 76, display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', color}}>
				<div style={{overflow: 'hidden', fontFamily: heading, fontWeight: 600, fontSize: 104, letterSpacing: '-0.045em', lineHeight: 1.2}}>
					<div style={{transform: `translateY(${go(local, 0, 14, 60, 0)}%)`, opacity: go(local, 0, 6)}}>{all[shot.id].name}</div>
				</div>
				<div style={{fontFamily: body, fontSize: 36, fontWeight: 500, opacity: 0.7}}>{all[shot.id].category}</div>
			</div>
		</AbsoluteFill>
	);
};

const BloomLocal: React.FC<{color: string; start: number}> = ({color, start}) => <Bloom color={color} at={start} length={20} y={446} />;
