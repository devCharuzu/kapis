import React from 'react';
import {AbsoluteFill, Easing, Sequence, random, useCurrentFrame} from 'remotion';
import {Framed} from '../Framed';
import {Pattern} from '../Pattern';
import {all} from '../layout';
import {go, inOut, pulse} from '../parts';
import {BEAT, body, deep, heading, ink, lagoon, lamp} from '../theme';

const SHOT = BEAT * 2;

/** The name, large and faint behind the window, and small in the corner. */
const Title: React.FC<{id: string; color: string; ghost: string}> = ({id, color, ghost}) => {
	const frame = useCurrentFrame();
	return (
		<>
			<div style={{position: 'absolute', top: 150, left: 0, whiteSpace: 'nowrap', fontFamily: heading, fontWeight: 600, fontSize: 640, letterSpacing: '-0.05em', lineHeight: 1, color: ghost, transform: `translateX(${120 - frame * 5}px)`}}>
				{all[id].name}
			</div>
			<div style={{position: 'absolute', left: 110, bottom: 74, overflow: 'hidden', display: 'flex', alignItems: 'baseline', gap: 28, color, fontFamily: heading, fontWeight: 600, fontSize: 92, letterSpacing: '-0.045em', lineHeight: 1.2, zIndex: 2}}>
				<span style={{display: 'inline-block', transform: `translateY(${go(frame, 6, 18, 110, 0)}%)`}}>{all[id].name}</span>
				<span style={{fontFamily: body, fontWeight: 500, fontSize: 34, letterSpacing: 0, opacity: 0.65 * go(frame, 14, 14)}}>{all[id].category}</span>
			</div>
		</>
	);
};

/** A point in space for a window to turn around. */
const Space: React.FC<{x?: number; y?: number; transform: string; children: React.ReactNode; origin?: string}> = ({x = 960, y = 470, transform, children, origin}) => (
	<div style={{position: 'absolute', left: x, top: y, width: 0, height: 0, perspective: 1600}}>
		<div style={{position: 'absolute', transform, transformOrigin: origin ?? '0 0'}}>{children}</div>
	</div>
);

const spring = (frame: number, from: number, speed = 0.16, damp = 0.075) => from * Math.cos(frame * speed) * Math.exp(-frame * damp);

const Mercury: React.FC = () => {
	const frame = useCurrentFrame();
	const turn = go(frame, 0, SHOT, 0, 1, Easing.out(Easing.cubic));
	return (
		<AbsoluteFill style={{background: 'radial-gradient(1100px 760px at 50% 44%, #333846, #11131A)'}}>
			<Pattern color="#FFFFFF" opacity={0.05} />
			<Title id="mercury" color="#fff" ghost="rgba(255,255,255,.05)" />
			<div style={{position: 'absolute', left: -500 + frame * 42, top: -200, width: 300, height: 1500, background: 'linear-gradient(90deg, transparent, rgba(255,255,255,.2), transparent)', transform: 'rotate(18deg)', filter: 'blur(26px)'}} />
			<Space transform={`rotateY(${58 - turn * 72}deg) rotateX(${10 - turn * 5}deg) scale(${0.86 + turn * 0.18})`}>
				<Framed id="mercury" win={{w: 680, h: 400}} zoom={1.45} dark radius={18} />
			</Space>
		</AbsoluteFill>
	);
};

const Gilded: React.FC = () => {
	const frame = useCurrentFrame();
	const lit = go(frame, 8, 12);
	return (
		<AbsoluteFill style={{background: '#43212A'}}>
			<Pattern color="#F3CF78" opacity={0.075} size={104} speed={0} />
			<AbsoluteFill style={{background: 'rgba(16,6,9,.62)', opacity: 1 - lit}} />
			{/* A gallery lamp */}
			<div style={{position: 'absolute', left: 960 - 900, top: -60, width: 1800, height: 1180, background: 'linear-gradient(rgba(255,226,160,.5), rgba(255,214,130,.12) 62%, transparent 92%)', clipPath: 'polygon(42% 0, 58% 0, 96% 100%, 4% 100%)', filter: 'blur(22px)', opacity: lit}} />
			<div style={{position: 'absolute', left: 840, top: 0, width: 240, height: 20, borderRadius: '0 0 12px 12px', background: 'linear-gradient(#8A5A1C, #E2B35A)'}} />
			<Title id="gilded" color="#FFF1CF" ghost="rgba(255,220,150,.045)" />
			<Space y={150} transform={`rotate(${spring(frame, 5.5)}deg)`}>
				<div style={{position: 'absolute', left: -560, top: 20, width: 1120, height: 640, background: 'rgba(0,0,0,.6)', filter: 'blur(46px)', transform: 'translate(26px, 46px)'}} />
				<div style={{position: 'absolute', left: 0, top: 320}}>
					<Framed id="gilded" win={{w: 640, h: 360}} zoom={1.4} radius={18} />
				</div>
			</Space>
		</AbsoluteFill>
	);
};

const Neon: React.FC = () => {
	const frame = useCurrentFrame();
	// Two short stutters, then steady, as a real tube starts.
	const on = frame < 5 ? 0.12 : frame < 8 ? 0.75 : frame < 13 ? 0.2 : go(frame, 13, 5, 0.5, 1);
	return (
		<AbsoluteFill style={{background: '#0C0A18'}}>
			<Pattern color="#8C7BFF" opacity={0.1} size={110} speed={0} />
			<div style={{position: 'absolute', left: 960 - 900, top: 470 - 620, width: 1800, height: 1240, background: 'radial-gradient(closest-side, rgba(255,60,140,.3), rgba(40,170,255,.14) 55%, transparent)', opacity: on}} />
			<Title id="neon" color="#fff" ghost={`rgba(255,80,150,${0.07 * on})`} />
			<Space y={430} transform={`rotateX(${6 - frame * 0.06}deg) scale(${1 + frame * 0.0009})`}>
				<div style={{opacity: 0.25 + on * 0.75, filter: `brightness(${0.4 + on * 0.65})`}}>
					<Framed id="neon" win={{w: 700, h: 380}} zoom={1.4} dark radius={18} />
				</div>
				{/* On the wet floor below */}
				<div style={{position: 'absolute', top: 540, transform: 'scaleY(-0.55)', opacity: 0.5 * on, filter: 'blur(8px)'}}>
					<Framed id="neon" win={{w: 700, h: 380}} zoom={1.4} dark radius={18} content={false} />
				</div>
			</Space>
			<AbsoluteFill style={{background: 'linear-gradient(transparent 70%, #0C0A18 95%)'}} />
		</AbsoluteFill>
	);
};

const Parol: React.FC = () => {
	const frame = useCurrentFrame();
	const sway = spring(frame, 7, 0.1, 0.028);
	return (
		<AbsoluteFill style={{background: 'linear-gradient(#0B1130, #24215A)'}}>
			<Pattern color="#FFD98A" opacity={0.06} />
			{Array.from({length: 26}, (_, i) => {
				const r = (k: string) => random(`lights ${i} ${k}`);
				const size = 40 + r('size') * 130;
				return <div key={i} style={{position: 'absolute', left: r('x') * 1920 - size / 2 + frame * (r('v') - 0.5) * 1.2, top: r('y') * 1080 - size / 2 - frame * 0.4, width: size, height: size, borderRadius: '50%', background: ['#FFC24B', '#FF6A6A', '#5AD1C0', '#7C9BFF', '#FF8FC7'][i % 5], opacity: 0.1 + r('o') * 0.16, filter: `blur(${size * 0.06}px)`}} />;
			})}
			<Title id="parol" color="#fff" ghost="rgba(255,216,138,.05)" />
			<Space y={-260} transform={`rotate(${sway}deg)`}>
				<svg width="900" height="430" style={{position: 'absolute', left: -450, top: 0}}><path d="M450 0 92 420M450 0 808 420" stroke="#2F6B4A" strokeWidth="6" fill="none" /></svg>
				<div style={{position: 'absolute', left: 0, top: 736}}>
					<Framed id="parol" win={{w: 620, h: 370}} zoom={1.42} dark radius={18} />
				</div>
			</Space>
		</AbsoluteFill>
	);
};

const Candy: React.FC = () => {
	const frame = useCurrentFrame();
	const drop = go(frame, 0, 13, -900, 0, Easing.in(Easing.quad));
	const squash = frame < 13 ? -0.05 : spring(frame - 13, 0.17, 0.42, 0.13);
	const hop = frame < 13 ? 0 : -Math.abs(Math.sin((frame - 13) * 0.21)) * 70 * Math.exp(-(frame - 13) * 0.09);
	return (
		<AbsoluteFill style={{background: 'radial-gradient(1200px 800px at 50% 40%, #E9FBFC, #A9E3EA)'}}>
			<Pattern color="#D93A78" opacity={0.09} />
			<Title id="candy" color={ink} ghost="rgba(255,255,255,.42)" />
			{Array.from({length: 120}, (_, i) => {
				const r = (k: string) => random(`sprinkle ${i} ${k}`);
				const age = Math.max(frame - 13, 0);
				const angle = r('a') * Math.PI * 2;
				const speed = 34 + r('s') * 60;
				const far = (1 - Math.exp(-age * 0.07)) / 0.07;
				return <div key={i} style={{position: 'absolute', left: 960 + Math.cos(angle) * speed * far, top: 560 + Math.sin(angle) * speed * 0.66 * far + age * age * 0.2, width: 34, height: 12, borderRadius: 9, background: ['#FF5C8A', '#FFC24B', '#5AC8FA', '#7ED957', '#A97BFF', '#FF8A3D'][i % 6], transform: `rotate(${r('t') * 360 + age * (r('w') - 0.5) * 22}deg)`, opacity: frame < 13 ? 0 : 1, boxShadow: 'inset 0 2px 0 rgba(255,255,255,.55)'}} />;
			})}
			<Space y={800} transform={`translateY(${drop + hop}px) scale(${1 + squash}, ${1 - squash})`}>
				<div style={{position: 'absolute', top: -350}}>
					<Framed id="candy" win={{w: 640, h: 380}} zoom={1.42} radius={18} />
				</div>
			</Space>
		</AbsoluteFill>
	);
};

const Tide: React.FC = () => {
	const frame = useCurrentFrame();
	return (
		<AbsoluteFill style={{background: 'radial-gradient(1200px 900px at 50% 44%, #7FD3DC, #1C7C9C)'}}>
			<Pattern color="#FFFFFF" opacity={0.1} speed={1.1} />
			<svg width="1920" height="1080" style={{position: 'absolute', inset: 0}}>
				{[0, 1, 2, 3, 4].map((i) => {
					const age = (frame + i * 22) / 110;
					const grow = age * 900;
					return <rect key={i} x={960 - 520 - grow / 2} y={470 - 330 - grow / 2} width={1040 + grow} height={660 + grow} rx={90 + grow / 2.6} fill="none" stroke="#fff" strokeWidth={9 * (1 - age) + 1} opacity={0.5 * Math.max(0, 1 - age)} />;
				})}
			</svg>
			<Title id="tide" color="#fff" ghost="rgba(255,255,255,.1)" />
			<Space y={460} transform={`translate(${Math.sin(frame / 15) * 16}px, ${Math.cos(frame / 12) * 12}px) rotate(${Math.sin(frame / 17 + 1) * 2.6}deg) rotateX(${Math.sin(frame / 14) * 5}deg) scale(${go(frame, 0, 30, 0.9, 1)})`}>
				<div style={{position: 'absolute', left: -540, top: -300, width: 1080, height: 640, borderRadius: 90, background: 'rgba(4,50,72,.5)', filter: 'blur(44px)', transform: 'translateY(50px)'}} />
				<Framed id="tide" win={{w: 640, h: 370}} zoom={1.42} radius={18} />
			</Space>
		</AbsoluteFill>
	);
};

/** Six frames, each in a place of its own. Each pushes in over the last from a new side. */
const worlds: {Scene: React.FC; from: [number, number]}[] = [
	{Scene: Mercury, from: [0, 0]}, {Scene: Gilded, from: [1, 0]}, {Scene: Neon, from: [0, 1]}, {Scene: Parol, from: [0, -1]}, {Scene: Candy, from: [-1, 0]}, {Scene: Tide, from: [0, 1]},
];
const World: React.FC<{Scene: React.FC; from: [number, number]}> = ({Scene, from: [x, y]}) => {
	const frame = useCurrentFrame();
	const p = 1 - go(frame, 0, 16, 0, 1, inOut);
	const leave = go(frame, SHOT, 16, 0, 1, inOut);
	return (
		<AbsoluteFill style={{transform: `translate(${x * p * 100}%, ${y * p * 100}%) scale(${1 - leave * 0.08})`, overflow: 'hidden', borderRadius: p > 0.001 ? 60 : 0, filter: leave ? `brightness(${1 - leave * 0.5})` : undefined}}>
			<Scene />
		</AbsoluteFill>
	);
};

const rest = [
	'bloom', 'denim', 'porcelain', 'jeepney', 'postcard', 'deco', 'aura', 'lace', 'bamboo', 'picnic',
	'inabel', 'stained-glass', 'autumn', 'blocks', 'glass', 'nightlight', 'monstera', 'frost', 'bintana',
];
const night = new Set(['aura', 'nightlight', 'frost']);
/** One was shown before the montage, and six in it. */
const SHOWN = 7;

/** The others, flying past the camera while the count runs up to 26. */
const Flight: React.FC = () => {
	const frame = useCurrentFrame();
	const LENGTH = BEAT * 4;
	const gap = 640;
	const travel = go(frame, 0, LENGTH - 8, 0, 1, Easing.bezier(0.4, 0.05, 0.75, 0.9)) * (rest.length * gap + 900);
	const passed = rest.filter((_, i) => travel > i * gap + 620).length;
	const count = Math.min(SHOWN + passed, 26);
	const last = Math.max(...rest.map((_, i) => {
		const at = i * gap + 620;
		return travel > at ? at : -9999;
	}));
	const bump = Math.exp(-(travel - last) / 260);
	return (
		<AbsoluteFill style={{background: `radial-gradient(900px 640px at 50% 50%, #1F6A64, ${lagoon} 48%, ${deep})`, overflow: 'hidden'}}>
			{/* Shell panes rushing outwards */}
			{Array.from({length: 11}, (_, i) => {
				const z = (((travel * 0.5 + i * 420) % 4620) + 4620) % 4620;
				const s = 900 / (4900 - z);
				return <div key={i} style={{position: 'absolute', left: 960 - 760 * s, top: 540 - 430 * s, width: 1520 * s, height: 860 * s, borderRadius: 170 * s, border: `${Math.max(1, 5 * s)}px solid rgba(221,239,233,.16)`, opacity: Math.min(1, z / 1400)}} />;
			})}
			<div style={{position: 'absolute', left: 960, top: 540, width: 0, height: 0, perspective: 1000, transformStyle: 'preserve-3d'}}>
				{rest.map((id, i) => {
					const z = travel - i * gap - 1900 + 1000;
					if (z > 860 || z < -5200) return null;
					const angle = i * 2.4 + 0.5;
					return (
						<div key={id} style={{position: 'absolute', transform: `translate3d(${Math.cos(angle) * 660}px, ${Math.sin(angle) * 390}px, ${z}px) rotateY(${-Math.cos(angle) * 20}deg) rotateX(${Math.sin(angle) * 14}deg)`, opacity: go(z, -5200, 1500, 0, 1, Easing.linear) * (1 - go(z, 640, 200, 0, 1, Easing.linear)), zIndex: Math.round(z + 6000)}}>
							<Framed id={id} win={{w: 480, h: 310}} zoom={1.25} dark={night.has(id)} radius={18} />
						</div>
					);
				})}
			</div>
			<div style={{position: 'absolute', left: 960 - 250, top: 540 - 190, width: 500, height: 380, borderRadius: 96, background: count === 26 ? lamp : lagoon, border: `6px solid ${count === 26 ? '#FFE09A' : 'rgba(221,239,233,.28)'}`, boxSizing: 'border-box', boxShadow: '0 40px 110px rgba(2,20,19,.6)', transform: `scale(${1 + bump * 0.07})`, zIndex: 9999, display: 'flex', alignItems: 'center', justifyContent: 'center', color: count === 26 ? ink : '#fff', fontFamily: heading, fontWeight: 600, fontSize: 290, letterSpacing: '-0.06em', lineHeight: 1, paddingRight: 16}}>
				{count}
			</div>
		</AbsoluteFill>
	);
};

export const Montage: React.FC = () => {
	const frame = useCurrentFrame();
	return (
		<AbsoluteFill style={{background: '#11131A'}}>
			<AbsoluteFill style={{transform: `scale(${pulse(frame, 0.006)})`}}>
				{worlds.map((world, i) => (
					<Sequence key={i} from={i * SHOT} durationInFrames={SHOT + (i === worlds.length - 1 ? 0 : 18)}><World {...world} /></Sequence>
				))}
			</AbsoluteFill>
			<Sequence from={worlds.length * SHOT}><Flight /></Sequence>
		</AbsoluteFill>
	);
};
