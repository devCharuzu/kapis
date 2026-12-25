import React from 'react';
import {Composition} from 'remotion';
import {LENGTH, Promo} from './Promo';
import {FPS} from './theme';

export const Root: React.FC = () => (
	<Composition id="Promo" component={Promo} width={1920} height={1080} fps={FPS} durationInFrames={LENGTH} defaultProps={{sound: true}} />
);
