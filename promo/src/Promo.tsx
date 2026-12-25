import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile} from 'remotion';
import '@fontsource/sora/600.css';
import '@fontsource/figtree/500.css';
import '@fontsource/figtree/600.css';
import '@fontsource/inter/400.css';
import '@fontsource/inter/500.css';
import '@fontsource/inter/600.css';
import {WithPictures} from './Framed';
import {BAR} from './theme';
import {Close} from './scenes/Close';
import {Fits} from './scenes/Fits';
import {Menu} from './scenes/Menu';
import {Montage} from './scenes/Montage';
import {Same} from './scenes/Same';
import {Wall} from './scenes/Wall';
import {Yours} from './scenes/Yours';

/** Lengths in bars. make-sound.py uses the same plan. */
const plan: [React.FC, number][] = [[Same, 2], [Yours, 1], [Montage, 4], [Fits, 2], [Menu, 2], [Wall, 2], [Close, 3]];
export const LENGTH = plan.reduce((sum, [, bars]) => sum + bars, 0) * BAR;

export const Promo: React.FC<{sound: boolean}> = ({sound}) => {
	let at = 0;
	return (
		<AbsoluteFill style={{background: '#000'}}>
			<WithPictures>
				{plan.map(([Scene, bars], i) => {
					const from = at;
					at += bars * BAR;
					return <Sequence key={i} from={from} durationInFrames={bars * BAR} name={Scene.name}><Scene /></Sequence>;
				})}
			</WithPictures>
			{sound ? <Audio src={staticFile('sound.wav')} /> : null}
		</AbsoluteFill>
	);
};
