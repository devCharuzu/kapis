// The app's own layout rules (Sources/KapisCore/FrameLayout.swift), so that every frame here is drawn as the app draws it.
import packs from './packs.json';

export type Lining = {color: string; width: number; stitch?: string};
type Overlay = {image: string; anchor: string; x: number; y: number};
type Art = {corners: string[]; edges: Record<Side, string | string[]>; lining?: Lining; overlays: Overlay[]};
export type Pack = Art & {
	id: string; name: string; category: string; style: 'pixel' | 'smooth'; thickness: number;
	edgeFit: 'repeat' | 'stretch'; dark: Partial<Art> | null;
};
export type Side = 'top' | 'right' | 'bottom' | 'left';
export type Box = {x: number; y: number; w: number; h: number};
export type Piece = {src: string; box: Box; join: boolean; side?: Side; place: number};
export type Size = {w: number; h: number};
export type Layout = {
	size: Size; window: Box; corners: Piece[]; edges: Piece[]; overlays: Piece[]; lining?: Lining; pixel: boolean;
};

export const all = packs as unknown as Record<string, Pack>;
const SIDES: Side[] = ['top', 'right', 'bottom', 'left'];

export const artOf = (id: string, dark: boolean): Art => {
	const pack = all[id];
	return dark && pack.dark ? {...pack, ...pack.dark, overlays: pack.dark.overlays ?? pack.overlays} : pack;
};
export const pathOf = (id: string, name: string) => `frames/${id}/${name}`;
const list = (names: string | string[]) => (Array.isArray(names) ? names : [names]);
export const picturesOf = (id: string): string[] => {
	const names = [false, true].flatMap((dark) => {
		const art = artOf(id, dark);
		return [...art.corners, ...SIDES.flatMap((s) => list(art.edges[s])), ...art.overlays.map((o) => o.image)];
	});
	return [...new Set(names)].map((name) => pathOf(id, name));
};

/** All measures come back in video pixels. `zoom` is video pixels per point. */
export const layOut = (id: string, win: Size, zoom: number, dark: boolean, sizes: (src: string) => Size): Layout => {
	const pack = all[id];
	const art = artOf(id, dark);
	const snap = (points: number) => Math.round(points * zoom);
	const points = (name: string) => {
		const size = sizes(pathOf(id, name));
		return {w: size.w / 2, h: size.h / 2};
	};
	const w = snap(win.w);
	const h = snap(win.h);
	const t = snap(pack.thickness);

	const overlays = art.overlays.map((o) => {
		const size = points(o.image);
		const ax = o.anchor.includes('left') ? 0 : o.anchor.includes('right') ? win.w : win.w / 2;
		const ay = o.anchor.includes('top') ? 0 : o.anchor.includes('bottom') ? win.h : win.h / 2;
		return {
			src: pathOf(id, o.image),
			box: {x: snap(ax + o.x - size.w / 2), y: snap(ay + o.y - size.h / 2), w: snap(size.w), h: snap(size.h)},
		};
	});
	const left = Math.max(t, ...overlays.map((o) => -o.box.x));
	const top = Math.max(t, ...overlays.map((o) => -o.box.y));
	const right = Math.max(t, ...overlays.map((o) => o.box.x + o.box.w - w));
	const bottom = Math.max(t, ...overlays.map((o) => o.box.y + o.box.h - h));
	const window: Box = {x: left, y: top, w, h};
	const outer: Box = {x: left - t, y: top - t, w: w + 2 * t, h: h + 2 * t};

	const corners: Piece[] = art.corners.map((name, i) => {
		const size = points(name);
		const cw = snap(size.w);
		const ch = snap(size.h);
		const atRight = i === 1 || i === 2;
		const atBottom = i === 2 || i === 3;
		return {
			src: pathOf(id, name), join: false, place: i,
			box: {x: atRight ? outer.x + outer.w - cw : outer.x, y: atBottom ? outer.y + outer.h - ch : outer.y, w: cw, h: ch},
		};
	});

	const edges = SIDES.flatMap((side): Piece[] => {
		const across = side === 'top' || side === 'bottom';
		const [a, b] = {top: [0, 1], right: [1, 2], bottom: [3, 2], left: [0, 3]}[side];
		const start = across ? corners[a].box.x + corners[a].box.w : corners[a].box.y + corners[a].box.h;
		const end = across ? corners[b].box.x : corners[b].box.y;
		const names = list(art.edges[side]);
		const lengths = names.map((name) => (across ? points(name).w : points(name).h) * zoom);
		return tiles(lengths, start, end, pack.style === 'pixel', pack.edgeFit === 'stretch').map((tile, i, every) => ({
			src: pathOf(id, names[tile.image]), join: tile.join, side,
			place: every.length < 2 ? 0.5 : i / (every.length - 1),
			box: {
				top: {x: tile.from, y: outer.y, w: tile.to - tile.from, h: t},
				bottom: {x: tile.from, y: window.y + h, w: tile.to - tile.from, h: t},
				left: {x: outer.x, y: tile.from, w: t, h: tile.to - tile.from},
				right: {x: window.x + w, y: tile.from, w: t, h: tile.to - tile.from},
			}[side],
		}));
	});

	return {
		size: {w: left + w + right, h: top + h + bottom}, window, corners, edges,
		overlays: overlays.map((o, i) => ({...o, join: false, place: i, box: {...o.box, x: o.box.x + left, y: o.box.y + top}})),
		lining: art.lining && {...art.lining, width: Math.max(art.lining.width * zoom, 1)}, pixel: pack.style === 'pixel',
	};
};

type Tile = {image: number; from: number; to: number; join: boolean};
const tiles = (lengths: number[], start: number, end: number, pixel: boolean, stretch: boolean): Tile[] => {
	const length = end - start;
	if (length <= 0) return [];
	if (stretch) return [{image: 0, from: start, to: end, join: false}];
	let count = 0;
	let natural = 0;
	while (natural + lengths[count % lengths.length] <= length) natural += lengths[count++ % lengths.length];

	const result: Tile[] = [];
	let at = start;
	if (pixel && count > 0) {
		let spare = Math.round(length - natural);
		for (let i = 0; i < count; i++) {
			const image = i % lengths.length;
			const next = Math.round(at + lengths[image]);
			result.push({image, from: at, to: next, join: false});
			at = next;
			const share = i === count - 1 ? end - at : Math.floor(spare / (count - i));
			spare -= share;
			if (share > 0) {
				result.push({image, from: at, to: at + share, join: true});
				at += share;
			}
		}
		return result;
	}
	const extra = lengths[count % lengths.length];
	if (count === 0 || natural + extra - length < length - natural) {
		natural += extra;
		count++;
	}
	let travelled = 0;
	for (let i = 0; i < count; i++) {
		travelled += lengths[i % lengths.length];
		const next = i === count - 1 ? end : Math.round(start + (travelled * length) / natural);
		result.push({image: i % lengths.length, from: at, to: next, join: false});
		at = next;
	}
	return result;
};
