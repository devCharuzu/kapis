import React from 'react';
import {AbsoluteFill, Easing, useCurrentFrame} from 'remotion';
import {Framed} from '../Framed';
import {Bloom, Headline, go} from '../parts';
import {ink} from '../theme';

/** Not yours. The first frame snaps together. */
export const Yours: React.FC = () => {
	const frame = useCurrentFrame();
	const reveal = go(frame, 0, 54, 0, 1, Easing.linear);
	const kick = frame < 58 ? go(frame, 0, 12, 1.03, 1) : go(frame, 58, 16, 1.02, 1);
	return (
		<AbsoluteFill style={{background: '#E9EDEE'}}>
			<Bloom color="#E7DBF3" at={0} length={30} y={440} />
			<div style={{position: 'absolute', left: 960, top: 440, transform: `scale(${kick})`}}>
				<Framed id="banig" win={{w: 600, h: 1100 / 3}} zoom={1.5} radius={18} reveal={reveal} />
			</div>
			<Headline text="Not yours." at={14} size={128} color={ink} style={{top: 838}} />
		</AbsoluteFill>
	);
};
