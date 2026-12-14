import { replaceState } from '$app/navigation';
import { DADOS, type Filtro } from './config';
import type { Escola, FC, ItemBusca, MunicipioProps, Resumo } from './types';

type EstadoProps = { uf: string; nome: string; slug: string; total: number };

/**
 * Estado global da aplicação.
 * Os GeoJSONs usam $state.raw: um proxy profundo em milhares de coordenadas
 * deixava o mapa travado (cada leitura virava uma dependência reativa).
 */
class App {
	resumo = $state.raw<Resumo | null>(null);
	estados = $state.raw<FC<EstadoProps> | null>(null);
	busca = $state.raw<ItemBusca[]>([]);

	uf = $state<string | null>(null);
	municipios = $state.raw<FC<MunicipioProps> | null>(null);
	municipio = $state.raw<MunicipioProps | null>(null);
	escolas = $state.raw<Escola[] | null>(null);
	escolaFoco = $state<string | null>(null);

	filtro = $state<Filtro>('Todas');
	carregando = $state(false);
	erro = $state<string | null>(null);

	private cache = new Map<string, any>();
	private seq = 0;

	private async json<T>(url: string): Promise<T> {
		if (this.cache.has(url)) return this.cache.get(url);
		const res = await fetch(url);
		if (!res.ok) throw new Error(`${res.status} ao carregar ${url}`);
		const data = await res.json();
		this.cache.set(url, data);
		return data;
	}

	get nomeUF() {
		return this.uf ? (this.resumo?.ufs[this.uf]?.nome ?? this.uf) : null;
	}

	async init() {
		try {
			const [resumo, estados] = await Promise.all([
				this.json<Resumo>(`${DADOS}/resumo.json`),
				this.json<FC<EstadoProps>>(`${DADOS}/estados.json`)
			]);
			this.resumo = resumo;
			this.estados = estados;
			this.json<ItemBusca[]>(`${DADOS}/busca.json`).then((b) => (this.busca = b));
			await this.lerHash();
		} catch (e) {
			this.erro = 'Não foi possível carregar os dados. Rode `python scripts/data.py` e recarregue.';
			console.error(e);
		}
	}

	async selecionarUF(uf: string, { manterMunicipio = false } = {}) {
		const r = this.resumo?.ufs[uf];
		if (!r) return;
		const s = ++this.seq;
		this.uf = uf;
		if (!manterMunicipio) this.limparMunicipio();
		this.carregando = true;
		try {
			const fc = await this.json<FC<MunicipioProps>>(`${DADOS}/uf/${r.slug}.json`);
			if (s === this.seq) this.municipios = fc;
		} finally {
			if (s === this.seq) this.carregando = false;
		}
		this.salvarHash();
	}

	async selecionarMunicipio(id: number, uf?: string) {
		if (uf && uf !== this.uf) await this.selecionarUF(uf, { manterMunicipio: true });
		const f = this.municipios?.features.find((f) => f.properties.id === id);
		if (!f) return;
		this.municipio = f.properties;
		this.escolas = null;
		this.escolaFoco = null;
		this.salvarHash();
		const lista = await this.json<Escola[]>(`${DADOS}/escolas/${id}.json`);
		if (this.municipio?.id === id) this.escolas = lista;
	}

	limparMunicipio() {
		this.municipio = null;
		this.escolas = null;
		this.escolaFoco = null;
		this.salvarHash();
	}

	voltarBrasil() {
		this.seq++;
		this.uf = null;
		this.municipios = null;
		this.carregando = false;
		this.limparMunicipio();
	}

	/** #/SP/3550308 — permite compartilhar o link de um estado ou município */
	private salvarHash() {
		if (typeof window === 'undefined') return;
		const h = this.uf ? `#/${this.uf}${this.municipio ? `/${this.municipio.id}` : ''}` : location.pathname;
		try {
			replaceState(h, {});
		} catch {
			/* roteador ainda não iniciado */
		}
	}

	private async lerHash() {
		const [, uf, id] = location.hash.split('/');
		if (uf && this.resumo?.ufs[uf]) {
			if (id) await this.selecionarMunicipio(Number(id), uf);
			else await this.selecionarUF(uf);
		}
	}
}

export const app = new App();

/** valor de um município/estado segundo o filtro de rede */
export function valor(p: Record<string, any>, filtro: Filtro) {
	return (filtro === 'Todas' ? p.total : p[`dep_${filtro}`]) ?? 0;
}
