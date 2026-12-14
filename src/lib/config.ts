export const DEPENDENCIAS = ['Municipal', 'Estadual', 'Federal', 'Privada'] as const;
export type Dependencia = (typeof DEPENDENCIAS)[number];
export type Filtro = Dependencia | 'Todas';

/** Uma cor por rede de ensino — usadas na barra de composição, nos chips e nos pontos do mapa */
export const COR_DEP: Record<Dependencia, string> = {
	Municipal: '#5EC4A6',
	Estadual: '#6E9CF0',
	Federal: '#EE7FA6',
	Privada: '#BBA3F5'
};

/** Rampa do coroplético: da ardósia ao amarelo-giz */
export const RAMPA = ['#2B3B36', '#3F5A4C', '#6E8A55', '#A9B457', '#E0C95A', '#F7E58F'];
export const SEM_DADOS = '#202B28';

export const CORES_MAPA = {
	fundo: '#121B18',
	agua: '#0C1412',
	terra: '#16211E',
	contorno: '#0E1614',
	destaque: '#F7F3E3'
};

/**
 * Mapa base vetorial gratuito e sem chave (OpenFreeMap).
 * A CARTO passou a exigir chave de API em set/2026 — por isso o mapa antigo parou.
 */
export const ESTILO_BASE = 'https://tiles.openfreemap.org/styles/dark';

export const BRASIL_BOUNDS: [[number, number], [number, number]] = [
	[-74.2, -34.0],
	[-34.6, 5.4]
];

export const DADOS = '/data/v2';
