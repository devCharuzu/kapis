import React from 'react';
import {AbsoluteFill, Easing, useCurrentFrame} from 'remotion';
import {Framed} from '../Framed';
import {Pattern} from '../Pattern';
import {Bloom, Headline, go, inOut} from '../parts';
import {ink} from '../theme';

/** Not yours. The window swings round as its first frame snaps together. */
export const Yours: React.FC = () => {
	const frame = useCurrentFrame();
	const reveal = go(frame, 0, 54, 0, 1, Easing.linear);
	const swing = go(frame, 0, 26) * (1 - go(frame, 40, 60, 0, 1, inOut));
	const kick = frame < 58 ? go(frame, 0, 12, 1.03, 1) : go(frame, 58, 18, 1.035, 1);
	return (
		<AbsoluteFill style={{background: '#D5E3E0'}}>
			<Bloom color="#E7DBF3" at={0} length={30} y={440} />
			<Pattern color="#5A2A86" opacity={0.085} speed={0.6} />
			<div style={{position: 'absolute', left: 960, top: 440, width: 0, height: 0, perspective: 1700}}>
				<div style={{position: 'absolute', transform: `rotateX(${swing * 13}deg) rotateY(${swing * -25}deg) scale(${kick})`}}>
					<div style={{position: 'absolute', left: -500, top: -300, width: 1000, height: 640, borderRadius: 60, background: 'rgba(60,20,90,.28)', filter: 'blur(60px)', transform: 'translateY(70px)', opacity: reveal}} />
					<Framed id="banig" win={{w: 600, h: 1100 / 3}} zoom={1.5} radius={18} reveal={reveal} />
				</div>
			</div>
			<Headline text="Not yours." at={14} size={132} color={ink} style={{top: 838}} />
		</AbsoluteFill>
	);
};
