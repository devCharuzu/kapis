import React, {createContext, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState} from 'react';
import {Easing, continueRender, delayRender, interpolate, staticFile} from 'remotion';
import {all, layOut, picturesOf, type Box, type Piece, type Size} from './layout';

type Pictures = Map<string, HTMLImageElement>;
const PicturesContext = createContext<Pictures>(new Map());

/** Loads every picture before the first video frame is drawn. */
export const WithPictures: React.FC<{children: React.ReactNode}> = ({children}) => {
	const [pictures, setPictures] = useState<Pictures | null>(null);
	const [handle] = useState(() => delayRender('Loading the frames', {timeoutInMilliseconds: 90000}));
	useEffect(() => {
		const found: Pictures = new Map();
		Promise.all(
			Object.keys(all).flatMap(picturesOf).map(async (path) => {
				const image = new Image();
				image.src = staticFile(path);
				await image.decode();
				found.set(path, image);
			}),
		).then(() => {
			setPictures(found);
			continueRender(handle);
		});
	}, [handle]);
	return pictures ? <PicturesContext.Provider value={pictures}>{children}</PicturesContext.Provider> : null;
};

type Props = {
	id: string;
	/** The window, in points. */
	win: Size;
	/** Video pixels per point. */
	zoom: number;
	dark?: boolean;
	radius?: number;
	/** 0 to 1. The corners land first, then the tiles run in from both ends. */
	reveal?: number;
	content?: boolean;
	style?: React.CSSProperties;
};

/** A window with its frame, centred on its own place. */
export const Framed: React.FC<Props> = ({id, win, zoom, dark = false, radius = 20, reveal = 1, content = true, style}) => {
	const pictures = useContext(PicturesContext);
	const canvas = useRef<HTMLCanvasElement>(null);
	const layout = useMemo(
		() => layOut(id, win, zoom, dark, (src) => {
			const image = pictures.get(src)!;
			return {w: image.naturalWidth, h: image.naturalHeight};
		}),
		[id, win.w, win.h, zoom, dark, pictures],
	);

	useLayoutEffect(() => {
		const c = canvas.current!.getContext('2d')!;
		const {window: w, size} = layout;
		c.clearRect(0, 0, size.w, size.h);
		c.imageSmoothingEnabled = !layout.pixel;
		c.imageSmoothingQuality = 'high';
		const r = radius * zoom;

		const put = (piece: Piece, box: Box, alpha: number) => {
			if (alpha <= 0) return;
			const image = pictures.get(piece.src)!;
			c.globalAlpha = Math.min(alpha, 1);
			const flat = piece.side === 'top' || piece.side === 'bottom';
			if (piece.join) {
				const sx = flat ? image.naturalWidth - 1 : 0;
				const sy = flat ? 0 : image.naturalHeight - 1;
				c.drawImage(image, sx, sy, flat ? 1 : image.naturalWidth, flat ? image.naturalHeight : 1, box.x, box.y, box.w, box.h);
			} else c.drawImage(image, box.x, box.y, box.w, box.h);
		};
		const part = (from: number, to: number, easing = Easing.out(Easing.back(1.6))) =>
			interpolate(reveal, [from, to], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing});

		c.save();
		c.beginPath();
		c.rect(0, 0, size.w, size.h);
		c.roundRect(w.x, w.y, w.w, w.h, r);
		c.clip('evenodd');
		for (const piece of layout.corners) {
			const p = reveal >= 1 ? 1 : part(piece.place * 0.09, piece.place * 0.09 + 0.22);
			const away = (1 - p) * 60 * zoom;
			const [dx, dy] = [[-1, -1], [1, -1], [1, 1], [-1, 1]][piece.place];
			put(piece, {...piece.box, x: piece.box.x + dx * away, y: piece.box.y + dy * away}, p * 1.4);
		}
		c.restore();
		for (const piece of layout.edges) {
			const inward = 1 - Math.abs(piece.place * 2 - 1);
			const p = reveal >= 1 ? 1 : part(0.42 + inward * 0.36, 0.42 + inward * 0.36 + 0.2);
			const away = (1 - p) * 34 * zoom;
			const [dx, dy] = {top: [0, -1], bottom: [0, 1], left: [-1, 0], right: [1, 0]}[piece.side!];
			put(piece, {...piece.box, x: piece.box.x + dx * away, y: piece.box.y + dy * away}, p * 1.3);
		}
		c.globalAlpha = reveal >= 1 ? 1 : part(0.85, 1, Easing.linear);
		if (layout.lining) {
			const l = layout.lining;
			c.beginPath();
			c.roundRect(w.x - l.width / 2, w.y - l.width / 2, w.w + l.width, w.h + l.width, r + l.width / 2);
			c.strokeStyle = l.color;
			c.lineWidth = l.width;
			c.stroke();
			if (l.stitch) {
				c.setLineDash([5 * zoom, 4 * zoom]);
				c.strokeStyle = l.stitch;
				c.lineWidth = 1.5 * zoom;
				c.stroke();
				c.setLineDash([]);
			}
		}
		for (const piece of layout.overlays) {
			const p = reveal >= 1 ? 1 : part(0.8, 1);
			const grow = {w: piece.box.w * p, h: piece.box.h * p};
			put(piece, {x: piece.box.x + (piece.box.w - grow.w) / 2, y: piece.box.y + (piece.box.h - grow.h) / 2, ...grow}, p);
		}
		c.globalAlpha = 1;
	}, [layout, radius, zoom, reveal, pictures]);

	const {window: w, size} = layout;
	return (
		// Centred on the window itself, so that thick and thin frames keep the window in the same place.
		<div style={{position: 'absolute', left: -(w.x + w.w / 2), top: -(w.y + w.h / 2), width: size.w, height: size.h, ...style}}>
			<Pane box={w} zoom={zoom} radius={radius} dark={dark} content={content} />
			<canvas ref={canvas} width={size.w} height={size.h} style={{position: 'absolute', inset: 0}} />
		</div>
	);
};

/** A quiet pretend window: enough to read as one, and no more. */
export const Pane: React.FC<{box: Box; zoom: number; radius: number; dark: boolean; content: boolean; shadow?: boolean}> = ({
	box, zoom, radius, dark, content, shadow,
}) => {
	const z = (n: number) => n * zoom;
	const [bg, bar, line, strong] = dark ? ['#23263A', '#2E324A', '#3B4060', '#7C86C8'] : ['#FFFFFF', '#F1F2F5', '#E2E5EA', '#B9BECA'];
	const bars: [number, number, number, number, string][] = [
		[24, 72, 0.15, 10, line], [24, 100, 0.11, 10, line], [24, 128, 0.17, 10, line], [24, 156, 0.13, 10, line],
		[0.29, 72, 0.36, 18, strong], [0.29, 112, 0.6, 10, line], [0.29, 138, 0.55, 10, line], [0.29, 164, 0.62, 10, line],
		[0.29, 190, 0.5, 10, line], [0.29, 216, 0.58, 10, line], [0.29, 242, 0.34, 10, line],
	];
	return (
		<div style={{
			position: 'absolute', left: box.x, top: box.y, width: box.w, height: box.h, borderRadius: z(radius), background: bg,
			overflow: 'hidden', boxShadow: shadow ? '0 30px 80px rgba(18,48,47,.16), 0 0 0 1px rgba(18,48,47,.06)' : undefined,
		}}>
			{content ? (
				<>
					<div style={{position: 'absolute', inset: 0, height: z(44), background: bar}} />
					{[0, 1, 2].map((i) => (
						<div key={i} style={{position: 'absolute', left: z(20 + i * 19), top: z(16), width: z(12), height: z(12), borderRadius: '50%', background: ['#FF5F57', '#FEBC2E', '#28C840'][i]}} />
					))}
					{bars.map(([x, y, w, h, colour], i) => (
						<div key={i} style={{position: 'absolute', left: x < 1 ? box.w * x : z(x), top: z(y), width: box.w * w, height: z(h), borderRadius: z(9), background: colour}} />
					))}
				</>
			) : null}
		</div>
	);
};
