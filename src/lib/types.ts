import type { Dependencia } from './config';

export type Contagem = { total: number; dep: Record<Dependencia, number>; paralisadas: number };

export type ResumoUF = Contagem & { slug: string; nome: string; municipios: number };
export type Resumo = { brasil: Contagem; ufs: Record<string, ResumoUF> };

export type MunicipioProps = {
	id: number;
	name: string;
	uf: string;
	total: number;
	paralisadas: number;
	dep_Municipal: number;
	dep_Estadual: number;
	dep_Federal: number;
	dep_Privada: number;
};

export type Feature<P> = {
	type: 'Feature';
	properties: P;
	geometry: { type: 'Polygon' | 'MultiPolygon'; coordinates: any };
};
export type FC<P> = { type: 'FeatureCollection'; features: Feature<P>[] };

/** [id, nome, uf, total] */
export type ItemBusca = [number, string, string, number];

/** Chaves curtas geradas por scripts/data.py */
export type Escola = {
	n: string; // nome
	i: string; // código INEP
	d: Dependencia;
	s: 'ativa' | 'paralisada';
	r?: string; // restrição de atendimento
	l?: string; // Urbana / Rural
	ld?: string; // localidade diferenciada
	e?: string; // endereço
	t?: string; // telefone
	p?: string; // porte
	et?: string; // etapas
	o?: string; // outras ofertas
	cp?: string; // categoria privada
	cv?: string; // conveniada
	rg?: string; // regulamentada
	lat?: number;
	lng?: number;
};
