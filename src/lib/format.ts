const nf = new Intl.NumberFormat('pt-BR');
export const num = (n: number | undefined | null) => nf.format(n ?? 0);

export const pct = (parte: number, total: number) => {
	if (!total || !parte) return '0%';
	const v = (parte / total) * 100;
	return v < 1 ? '<1%' : `${Math.round(v)}%`;
};

export function normalizar(s: string) {
	return s
		.normalize('NFD')
		.replace(/[̀-ͯ]/g, '')
		.toLowerCase();
}

/** "ESC MUL JOSE DA SILVA" -> "Esc Mul José da Silva" sem mexer em siglas curtas conhecidas */
const MINUSCULAS = new Set(['da', 'de', 'do', 'das', 'dos', 'e', 'em', 'a', 'o']);
const SIGLAS = new Set(['EE', 'EM', 'EMEF', 'EMEI', 'EEEF', 'EEEM', 'CEI', 'CMEI', 'CEU', 'IFRJ', 'IF', 'II', 'III', 'IV', 'EJA', 'CIEP', 'ETEC', 'SESI', 'SENAI', 'SESC', 'APAE', 'UE', 'EMEIEF', 'CE', 'CEM', 'EEF']);
export function nomeEscola(s: string) {
	return s
		.split(/\s+/)
		.map((w, i) => {
			if (SIGLAS.has(w)) return w;
			const l = w.toLowerCase();
			if (i > 0 && MINUSCULAS.has(l)) return l;
			return l.charAt(0).toUpperCase() + l.slice(1);
		})
		.join(' ');
}

/** quebras por quantis para o coroplético */
export function quebras(valores: number[], classes: number): number[] {
	const v = valores.filter((x) => x > 0).sort((a, b) => a - b);
	if (!v.length) return [];
	const out: number[] = [];
	for (let k = 1; k < classes; k++) {
		const q = v[Math.min(v.length - 1, Math.floor((k / classes) * v.length))];
		if (q > 1 && (!out.length || q > out[out.length - 1])) out.push(q);
	}
	return out;
}

export function bbox(geom: { type: string; coordinates: any }): [[number, number], [number, number]] {
	let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
	const visit = (c: any) => {
		if (typeof c[0] === 'number') {
			if (c[0] < minX) minX = c[0];
			if (c[0] > maxX) maxX = c[0];
			if (c[1] < minY) minY = c[1];
			if (c[1] > maxY) maxY = c[1];
		} else c.forEach(visit);
	};
	visit(geom.coordinates);
	return [[minX, minY], [maxX, maxY]];
}
