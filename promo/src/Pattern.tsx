import React, {useId} from 'react';
import {useCurrentFrame} from 'remotion';

/** Shell panes from the kapis icon, drawn as thin lines and drifting slowly. Felt more than seen. */
export const Pattern: React.FC<{color: string; opacity?: number; size?: number; speed?: number; style?: React.CSSProperties}> = ({
	color, opacity = 0.07, size = 132, speed = 0.35, style,
}) => {
	const frame = useCurrentFrame();
	const id = useId();
	const s = size;
	const g = s * 0.1;
	const pane = (x: number, y: number, flip: boolean) => (
		<g transform={`translate(${x + g / 2} ${y + g / 2})`}>
			<rect width={s - g} height={s - g} rx={s * 0.19} />
			<g transform={flip ? `translate(${s - g} 0) scale(-1 1)` : undefined}>
				<path d={`M${s * 0.4} ${s * 0.05}A${s * 0.38} ${s * 0.38} 0 0 1 ${s * 0.05} ${s * 0.4}M${s * 0.64} ${s * 0.05}A${s * 0.62} ${s * 0.62} 0 0 1 ${s * 0.05} ${s * 0.64}`} />
			</g>
		</g>
	);
	return (
		<svg width="1920" height="1080" style={{position: 'absolute', inset: 0, opacity, ...style}}>
			<defs>
				<pattern id={id} width={s * 2} height={s * 2} patternUnits="userSpaceOnUse" patternTransform={`translate(${-frame * speed} ${-frame * speed * 0.5})`}>
					<g fill="none" stroke={color} strokeWidth="2" strokeLinecap="round">
						{pane(0, 0, false)}{pane(s, 0, true)}{pane(0, s, true)}{pane(s, s, false)}
					</g>
				</pattern>
			</defs>
			<rect width="1920" height="1080" fill={`url(#${id})`} />
		</svg>
	);
};
