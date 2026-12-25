import React from 'react';
import {AbsoluteFill, Easing, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {Framed} from '../Framed';
import {all} from '../layout';
import {Pattern} from '../Pattern';
import {Headline, Pointer, go, inOut} from '../parts';
import {BEAT, deep, lagoon, lamp, mist, shell, system} from '../theme';

/** The same order and places as the real menu (Sources/KapisUI/MenuView.swift), 1.85 times larger. */
const S = 1.85;
const tabs: [string, string[]][] = [
	['Filipino', ['banig', 'bintana', 'parol', 'jeepney', 'inabel']],
	['Modern', ['mercury', 'glass', 'neon', 'aura', 'blocks', 'denim']],
	['Classic', ['gilded', 'lace', 'deco', 'porcelain', 'stained-glass']],
	['Playful', ['bloom', 'postcard', 'nightlight', 'picnic', 'candy']],
	['Nature', ['monstera', 'bamboo', 'tide', 'frost', 'autumn']],
];
const tabX = [16, 88, 164, 236, 310].map((x) => x * S);
const paneW = ((420 - 32 - 20) / 3) * S;
const paneH = 112 * S;
const gridTop = (16 + 28 + 16 + 28 + 12) * S;
const pane = (i: number) => ({x: 16 * S + (i % 3) * (paneW + 10 * S), y: gridTop + Math.floor(i / 3) * (paneH + 10 * S)});

/** What is clicked, and when. */
export const clicks = [
	{at: BEAT * 1.5, tab: 4}, {at: BEAT * 3, pick: 'tide', tab: 4}, {at: BEAT * 5, tab: 1}, {at: BEAT * 6, pick: 'neon', tab: 1},
];
const targets = clicks.map((c) => {
	if (!c.pick) return {x: tabX[c.tab] + 32 * S, y: (16 + 28 + 16 + 16) * S};
	const p = pane(tabs[c.tab][1].indexOf(c.pick));
	return {x: p.x + paneW * 0.56, y: p.y + paneH * 0.56};
});

/** The top of a Mac's screen, with the kapis icon in its place. */
const MenuBar: React.FC<{glow: number}> = ({glow}) => (
	<div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 54, background: 'rgba(247,241,230,.16)', color: shell, fontFamily: system, fontSize: 25, display: 'flex', alignItems: 'center', gap: 36, padding: '0 34px'}}>
		<span style={{fontWeight: 600}}>Safari</span>
		{['File', 'Edit', 'View', 'History', 'Window', 'Help'].map((name) => <span key={name} style={{fontWeight: 500, opacity: 0.88}}>{name}</span>)}
		<span style={{position: 'absolute', left: ICON - 32, top: 5, width: 64, height: 44, borderRadius: 10, background: `rgba(255,255,255,${0.26 * glow})`}} />
		<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke={shell} strokeWidth="2" strokeLinejoin="round" style={{position: 'absolute', left: ICON - 16, top: 11}}>
			<rect x="3" y="3" width="18" height="18" rx="5" /><path d="M12 3v18M3 12h18" /><path d="M12 12h9v4a5 5 0 0 1-5 5h-4z" fill={shell} />
		</svg>
		<span style={{position: 'absolute', right: 34, fontWeight: 500}}>Fri 9:41 AM</span>
	</div>
);
/** Where the icon sits, across the screen. */
const ICON = 1420;

export const Menu: React.FC = () => {
	const frame = useCurrentFrame();
	const done = clicks.filter((c) => frame >= c.at);
	const tab = done.at(-1)?.tab ?? 0;
	const picks = done.filter((c) => c.pick);
	const lit = picks.at(-1)?.pick ?? 'banig';
	const since = frame - (picks.at(-1)?.at ?? -100);
	const spots = [{x: 460, y: 760}, ...targets];
	const times = [0, ...clicks.map((c) => c.at - 5)];
	const move = {easing: inOut, extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
	const pressed = Math.max(...clicks.map((c) => interpolate(frame, [c.at - 5, c.at, c.at + 9], [0, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})));
	const dark = lit === 'neon';
	return (
		<AbsoluteFill style={{background: `radial-gradient(1200px 900px at 30% 40%, ${lagoon}, ${deep})`}}>
			<Pattern color="#FFFFFF" opacity={0.045} />
			<MenuBar glow={go(frame, 2, 10)} />
			<div style={{position: 'absolute', left: 520, top: 470, opacity: go(frame, 0, 12), transform: `scale(${since < 20 ? go(since, 0, 18, 1.05, 1) : go(frame, 0, 24, 0.94, 1)})`}}>
				<Framed id={lit} win={{w: 500, h: 350}} zoom={1.3} dark={dark} radius={18} />
			</div>
			<Headline text="One click." at={10} leave={BEAT * 7.4} size={128} color="#FFFFFF" style={{left: 118, right: 'auto', top: 852, textAlign: 'left'}} />
			<div style={{
				position: 'absolute', left: ICON - 210 * S, top: 84, width: 420 * S, height: (16 + 28 + 16 + 28 + 12 + 234 + 16 + 24 + 16) * S, borderRadius: 22 * S,
				background: '#F7F7F8', boxShadow: '0 50px 120px rgba(0,0,0,.45)', fontFamily: system, color: '#1D1D1F',
				transform: `scale(${go(frame, 4, 26, 0.72, 1, Easing.out(Easing.back(1.25)))})`, transformOrigin: '50% -16px', opacity: go(frame, 4, 8),
			}}>
				<div style={{position: 'absolute', left: 210 * S - 20, top: -18, width: 40, height: 20, background: '#F7F7F8', clipPath: 'polygon(50% 0, 100% 100%, 0 100%)'}} />
				<img src={staticFile('wordmark.svg')} style={{position: 'absolute', left: 16 * S, top: 18 * S, height: 24 * S}} />
				<div style={{position: 'absolute', right: 80 * S, top: 26 * S, display: 'flex', gap: 3 * S}}>
					{[0, 1, 2].map((i) => <div key={i} style={{width: 3.4 * S, height: 3.4 * S, borderRadius: '50%', background: '#1D1D1F'}} />)}
				</div>
				<div style={{position: 'absolute', right: 16 * S, top: 18 * S, width: 48 * S, height: 24 * S, borderRadius: 99, background: '#0F5A56'}}>
					<div style={{position: 'absolute', right: 2 * S, top: 2 * S, width: 28 * S, height: 20 * S, borderRadius: 99, background: '#fff'}} />
				</div>
				{tabs.map(([name], i) => (
					<div key={name} style={{
						position: 'absolute', left: tabX[i], top: 60 * S, height: 28 * S, padding: `0 ${12 * S}px`, borderRadius: 99, display: 'flex', alignItems: 'center',
						fontSize: 12.5 * S, fontWeight: 500, background: i === tab ? lagoon : 'transparent', color: i === tab ? '#fff' : '#1D1D1F',
					}}>{name}</div>
				))}
				{tabs[tab][1].map((id, i) => {
					const p = pane(i);
					const isLit = id === lit;
					return (
						<div key={id} style={{position: 'absolute', left: p.x, top: p.y, width: paneW, height: paneH, borderRadius: 14 * S, background: isLit ? lamp : 'rgba(0,0,0,.05)'}}>
							<Thumb id={id} />
							<div style={{position: 'absolute', left: 0, right: 0, bottom: 11 * S, textAlign: 'center', fontSize: 12.5 * S, fontWeight: isLit ? 600 : 400, color: isLit ? lagoon : '#1D1D1F'}}>
								{isLit ? '✓ ' : ''}{all[id].name}
							</div>
						</div>
					);
				})}
				<div style={{position: 'absolute', left: 16 * S, bottom: 20 * S, fontSize: 12.5 * S}}>Safari</div>
				<div style={{position: 'absolute', right: 16 * S, bottom: 15 * S, height: 24 * S, padding: `0 ${10 * S}px`, borderRadius: 7 * S, background: 'rgba(0,0,0,.07)', display: 'flex', alignItems: 'center', gap: 8 * S, fontSize: 12.5 * S}}>
					Usual frame
					<svg width={8 * S} height={12 * S} viewBox="0 0 8 12" fill="none" stroke="#1D1D1F" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M1.5 4.5 4 2l2.5 2.5M1.5 7.5 4 10l2.5-2.5" /></svg>
				</div>
				<Pointer x={interpolate(frame, times, spots.map((s) => s.x), move)} y={interpolate(frame, times, spots.map((s) => s.y), move)} pressed={pressed} size={52} />
			</div>
			<AbsoluteFill style={{background: mist, opacity: go(frame, BEAT * 7.6, BEAT * 0.4, 0, 1, Easing.in(Easing.quad))}} />
		</AbsoluteFill>
	);
};

/** As in the app: the window's size makes up for the frame's thickness, so all previews come out the same size. */
const Thumb: React.FC<{id: string}> = ({id}) => {
	const z = 0.28;
	const t = all[id].thickness;
	return (
		<div style={{position: 'absolute', left: paneW / 2, top: 46 * S, transform: 'scale(0.5)'}}>
			<Framed id={id} win={{w: Math.round(104 / z - 2 * t), h: Math.max(Math.round(70 / z - 2 * t), 120)}} zoom={z * S * 2} content={false} />
		</div>
	);
};
