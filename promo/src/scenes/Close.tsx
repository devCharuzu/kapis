import React from 'react';
import {AbsoluteFill, Easing, staticFile, useCurrentFrame} from 'remotion';
import {Headline, go, inOut} from '../parts';
import {BEAT, body, deep, lagoon, lamp, mist, narra} from '../theme';

const panes = ['#F7F1E6', '#E3E9F4', '#FBE7DC', '#DDEFE9', '#F7F1E6', '#D9DCCB', '#FBE7DC', '#DDEFE9', '#E3E9F4'];
/** The shell's growth rings, as drawn in Brand/icon.svg. True for the ones that curve from the top right. */
const flipped = [false, true, false, true, false, true, false, true, false];
/** The pane that stands for the window you are using. */
const lit = 5;
export const LIGHT = BEAT * 3;

/** The icon comes together, and one pane lights up. */
export const Close: React.FC = () => {
	const frame = useCurrentFrame();
	const glow = go(frame, LIGHT, 40);
	const body0 = go(frame, 0, 26, 0, 1, Easing.out(Easing.back(1.4)));
	const aside = go(frame, BEAT * 4 - 8, 34, 0, 1, inOut);
	const size = 400;
	return (
		<AbsoluteFill style={{background: mist}}>
			<AbsoluteFill style={{background: `radial-gradient(1500px 1000px at 50% 42%, ${lagoon}, ${deep})`, clipPath: `circle(${go(frame, 0, 30, 0, 1250)}px at 960px 470px)`}} />
			<div style={{position: 'absolute', left: 960 - size / 2 - aside * 390, top: 390 - size / 2 + (1 - aside) * 60}}>
				<div style={{position: 'absolute', left: size * 0.745, top: size * 0.5, width: 0, height: 0, boxShadow: `0 0 ${190 * glow}px ${110 * glow}px rgba(255,194,75,${0.34 * glow})`, borderRadius: '50%'}} />
				<svg width={size} height={size} viewBox="0 0 200 200" style={{position: 'relative', transform: `scale(${body0})`}}>
					<rect width="200" height="200" rx="46" fill="#1A524F" />
					<rect x="20" y="20" width="160" height="160" rx="20" fill={narra} />
					{panes.map((colour, i) => {
						const x = 30 + (i % 3) * 49;
						const y = 30 + Math.floor(i / 3) * 49;
						const p = go(frame, 14 + i * 7.5, 18, 0, 1, Easing.out(Easing.back(1.8)));
						return (
							<g key={i} transform={`translate(${x + 21} ${y + 21}) scale(${p}) translate(-21 -21)`}>
								<rect width="42" height="42" rx="9" fill={colour} />
								{i === lit ? <rect width="42" height="42" rx="9" fill={lamp} opacity={glow} /> : null}
								<g fill="none" stroke="#12403E" strokeOpacity=".2" strokeWidth="2.4" strokeLinecap="round" transform={flipped[i] ? 'translate(42 0) scale(-1 1)' : undefined}>
									<path d="M18 2A18 18 0 0 1 2 18M29 2A29 29 0 0 1 2 29" />
								</g>
							</g>
						);
					})}
				</svg>
			</div>
			<div style={{position: 'absolute', left: 960 - size / 2 - aside * 390 + size * 0.745, top: 390 + (1 - aside) * 60, width: 0, height: 0, mixBlendMode: 'screen'}}>
				<div style={{position: 'absolute', left: -420, top: -420, width: 840, height: 840, borderRadius: '50%', opacity: glow * (0.72 + 0.28 * go(frame, LIGHT + 4, 50, 1, 0)), background: 'radial-gradient(closest-side, rgba(255,206,106,.75), rgba(255,184,64,.26) 34%, rgba(255,170,50,.07) 66%, transparent)'}} />
			</div>
			<div style={{position: 'absolute', left: 830, top: 268, overflow: 'hidden', height: 250, width: 700}}>
				<img src={staticFile('wordmark.svg')} style={{height: 210, filter: 'brightness(0) invert(1)', transform: `translateY(${go(frame, BEAT * 4 + 18, 34, 130, 0)}%)`}} />
			</div>
			<Headline text="Let a little light in." at={BEAT * 5 + 10} size={104} color="#FFFFFF" style={{top: 660}} />
			<div style={{position: 'absolute', left: 0, right: 0, top: 838, display: 'flex', justifyContent: 'center', gap: 30, alignItems: 'center', fontFamily: body, fontSize: 38, fontWeight: 500, color: '#fff', opacity: go(frame, BEAT * 6 + 10, 26), transform: `translateY(${go(frame, BEAT * 6 + 10, 30, 24, 0)}px)`}}>
				<span style={{background: lamp, color: lagoon, fontWeight: 600, borderRadius: 99, padding: '14px 34px'}}>Free for Mac</span>
				<span style={{opacity: 0.8}}>github.com/devCharuzu/kapis</span>
			</div>
			<AbsoluteFill style={{background: '#000', opacity: go(frame, BEAT * 12 - 20, 20, 0, 1, Easing.linear)}} />
		</AbsoluteFill>
	);
};
