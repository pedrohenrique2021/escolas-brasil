<script lang="ts">
	import { onMount } from 'svelte';
	import 'maplibre-gl/dist/maplibre-gl.css';
	import type { Map as MLMap, GeoJSONSource, MapMouseEvent } from 'maplibre-gl';
	import { app, valor } from '$lib/app.svelte';
	import {
		BRASIL_BOUNDS, CORES_MAPA, COR_DEP, DEPENDENCIAS, ESTILO_BASE, RAMPA, SEM_DADOS
	} from '$lib/config';
	import { bbox, num, quebras, nomeEscola } from '$lib/format';

	let container: HTMLDivElement;
	let map: MLMap | undefined;
	let pronto = $state(false);
	let usandoFallback = $state(false);
	let tooltip = $state<{ x: number; y: number; titulo: string; linha: string } | null>(null);

	const VAZIO = { type: 'FeatureCollection', features: [] } as any;
	const FALLBACK: any = {
		version: 8,
		sources: {},
		layers: [{ id: 'fundo', type: 'background', paint: { 'background-color': CORES_MAPA.fundo } }]
	};

	// ---------- coroplético ----------
	let propriedade = $derived(app.filtro === 'Todas' ? 'total' : `dep_${app.filtro}`);

	let valoresAtuais = $derived.by(() => {
		if (app.uf && app.municipios) return app.municipios.features.map((f) => valor(f.properties, app.filtro));
		if (app.estados) return app.estados.features.map((f) => valor(f.properties, app.filtro));
		return [];
	});
	let limites = $derived(quebras(valoresAtuais, RAMPA.length));
	// com poucas classes, espalha as cores pela rampa inteira (a maior classe é sempre a mais clara)
	let cores = $derived.by(() => {
		const n = limites.length + 1;
		return Array.from({ length: n }, (_, k) => RAMPA[n === 1 ? RAMPA.length - 1 : Math.round((k * (RAMPA.length - 1)) / (n - 1))]);
	});

	let legenda = $derived.by(() => {
		const itens: { cor: string; rotulo: string }[] = [];
		if (!limites.length) return itens;
		const ini = [1, ...limites];
		ini.forEach((de, k) => {
			const ate = k < limites.length ? limites[k] - 1 : null;
			itens.push({
				cor: cores[k],
				rotulo: ate == null ? `${num(de)}+` : de >= ate ? num(de) : `${num(de)}–${num(ate)}`
			});
		});
		if (valoresAtuais.some((v) => v === 0)) itens.unshift({ cor: SEM_DADOS, rotulo: 'nenhuma' });
		return itens;
	});

	function corExpr(): any {
		const v = ['coalesce', ['get', propriedade], 0];
		const step: any[] = ['step', v, cores[0]];
		limites.forEach((b, k) => step.push(b, cores[k + 1]));
		return ['case', ['==', v, 0], SEM_DADOS, step];
	}

	// ---------- estilo base ----------
	function tingirMapaBase(m: MLMap) {
		const layers = m.getStyle().layers ?? [];
		for (const l of layers) {
			const id = l.id.toLowerCase();
			try {
				if (l.type === 'background') m.setPaintProperty(l.id, 'background-color', CORES_MAPA.fundo);
				else if (l.type === 'fill' && id.includes('water')) m.setPaintProperty(l.id, 'fill-color', CORES_MAPA.agua);
				else if (l.type === 'fill') m.setPaintProperty(l.id, 'fill-opacity', 0.25);
				else if (l.type === 'line' && id.includes('water')) m.setPaintProperty(l.id, 'line-color', CORES_MAPA.agua);
				else if (l.type === 'line') m.setPaintProperty(l.id, 'line-opacity', id.includes('boundary') ? 0 : 0.35);
				else if (l.type === 'symbol') {
					m.setPaintProperty(l.id, 'text-color', '#A9B8B1');
					m.setPaintProperty(l.id, 'text-halo-color', '#0E1614');
					m.setPaintProperty(l.id, 'text-halo-width', 1.2);
					m.setPaintProperty(l.id, 'icon-opacity', 0);
				}
			} catch {
				/* camada sem a propriedade */
			}
		}
	}

	function primeiraCamadaDeTexto(m: MLMap) {
		return m.getStyle().layers?.find((l) => l.type === 'symbol')?.id;
	}

	function adicionarCamadas(m: MLMap) {
		if (!usandoFallback) tingirMapaBase(m);
		const antes = primeiraCamadaDeTexto(m);

		m.addSource('estados', { type: 'geojson', data: VAZIO, promoteId: 'uf' });
		m.addSource('municipios', { type: 'geojson', data: VAZIO, promoteId: 'id' });
		m.addSource('escolas', { type: 'geojson', data: VAZIO, promoteId: 'i' });

		m.addLayer({ id: 'estados-fill', type: 'fill', source: 'estados', paint: { 'fill-color': SEM_DADOS, 'fill-opacity': 0.92 } }, antes);
		m.addLayer({ id: 'mun-fill', type: 'fill', source: 'municipios', paint: { 'fill-color': SEM_DADOS, 'fill-opacity': 0.94 } }, antes);
		m.addLayer({
			id: 'mun-line', type: 'line', source: 'municipios',
			paint: { 'line-color': CORES_MAPA.contorno, 'line-width': ['interpolate', ['linear'], ['zoom'], 4, 0.3, 9, 1.2] }
		}, antes);
		m.addLayer({
			id: 'estados-line', type: 'line', source: 'estados',
			paint: { 'line-color': CORES_MAPA.contorno, 'line-width': ['interpolate', ['linear'], ['zoom'], 3, 0.8, 8, 2.5] }
		}, antes);
		m.addLayer({
			id: 'estados-hover', type: 'line', source: 'estados',
			paint: { 'line-color': CORES_MAPA.destaque, 'line-width': 2, 'line-opacity': ['case', ['boolean', ['feature-state', 'hover'], false], 0.9, 0] }
		});
		m.addLayer({
			id: 'mun-hover', type: 'line', source: 'municipios',
			paint: { 'line-color': CORES_MAPA.destaque, 'line-width': 1.6, 'line-opacity': ['case', ['boolean', ['feature-state', 'hover'], false], 0.85, 0] }
		});
		m.addLayer({
			id: 'mun-sel', type: 'line', source: 'municipios', filter: ['==', ['get', 'id'], -1],
			paint: { 'line-color': CORES_MAPA.destaque, 'line-width': 2.5 }
		});

		const corDep: any = ['match', ['get', 'd'], ...DEPENDENCIAS.flatMap((d) => [d, COR_DEP[d]]), '#999'];
		m.addLayer({
			id: 'escolas-circle', type: 'circle', source: 'escolas',
			paint: {
				'circle-radius': [
					'interpolate', ['linear'], ['zoom'],
					7, ['case', ['boolean', ['feature-state', 'foco'], false], 7, 2.2],
					11, ['case', ['boolean', ['feature-state', 'foco'], false], 9, 4],
					15, ['case', ['boolean', ['feature-state', 'foco'], false], 12, 7]
				],
				'circle-color': corDep,
				'circle-opacity': ['case', ['==', ['get', 's'], 'paralisada'], 0, 0.95],
				'circle-stroke-color': ['case', ['boolean', ['feature-state', 'foco'], false], CORES_MAPA.destaque, ['==', ['get', 's'], 'paralisada'], corDep, '#0E1614'],
				'circle-stroke-width': ['case', ['boolean', ['feature-state', 'foco'], false], 3, ['==', ['get', 's'], 'paralisada'], 1.4, 0.8]
			}
		});
		pronto = true;
	}

	// ---------- interação ----------
	let hover: { source: string; id: string | number } | null = null;
	function setHover(source: string | null, id?: string | number) {
		if (!map) return;
		if (hover && (hover.source !== source || hover.id !== id)) {
			map.setFeatureState(hover, { hover: false });
			hover = null;
		}
		if (source && id != null && !hover) {
			hover = { source, id };
			map.setFeatureState(hover, { hover: true });
		}
	}

	function camadasInterativas() {
		return app.uf ? ['escolas-circle', 'mun-fill', 'estados-fill'] : ['estados-fill'];
	}

	function aoMover(e: MapMouseEvent) {
		if (!map || !pronto) return;
		const f = map.queryRenderedFeatures(e.point, { layers: camadasInterativas() })[0];
		if (!f) {
			setHover(null);
			tooltip = null;
			map.getCanvas().style.cursor = '';
			return;
		}
		const p = f.properties as any;
		map.getCanvas().style.cursor = 'pointer';
		const sufixo = app.filtro === 'Todas' ? 'escolas' : `escolas — rede ${app.filtro.toLowerCase()}`;
		if (f.layer.id === 'escolas-circle') {
			setHover(null);
			tooltip = { x: e.point.x, y: e.point.y, titulo: nomeEscola(p.n), linha: `${p.d}${p.s === 'paralisada' ? ' · paralisada' : ''}` };
		} else if (f.layer.id === 'mun-fill') {
			setHover('municipios', p.id);
			tooltip = { x: e.point.x, y: e.point.y, titulo: p.name, linha: `${num(valor(p, app.filtro))} ${sufixo}` };
		} else {
			if (app.uf === p.uf) return;
			setHover('estados', p.uf);
			tooltip = { x: e.point.x, y: e.point.y, titulo: p.nome, linha: `${num(valor(p, app.filtro))} ${sufixo}` };
		}
	}

	function aoClicar(e: MapMouseEvent) {
		if (!map || !pronto) return;
		const f = map.queryRenderedFeatures(e.point, { layers: camadasInterativas() })[0];
		if (!f) return;
		const p = f.properties as any;
		if (f.layer.id === 'escolas-circle') app.escolaFoco = p.i;
		else if (f.layer.id === 'mun-fill') app.selecionarMunicipio(p.id);
		else if (p.uf !== app.uf) app.selecionarUF(p.uf);
	}

	function padding() {
		const h = container?.clientHeight ?? 800;
		if (window.innerWidth < 768) return { top: 120, left: 24, right: 24, bottom: Math.round(h * (app.municipio ? 0.74 : 0.42)) };
		return { top: 80, left: 40, right: 40, bottom: 60 };
	}

	function enquadrar(b: [[number, number], [number, number]], maxZoom = 12) {
		if (!map) return;
		const m = map;
		// espera o layout (painéis laterais) estabilizar antes de enquadrar
		requestAnimationFrame(() => {
			m.resize();
			m.fitBounds(b, { padding: padding(), maxZoom, duration: matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 900 });
		});
	}

	// ---------- efeitos ----------
	$effect(() => {
		if (!pronto || !map) return;
		(map.getSource('estados') as GeoJSONSource).setData((app.estados as any) ?? VAZIO);
	});

	$effect(() => {
		if (!pronto || !map) return;
		(map.getSource('municipios') as GeoJSONSource).setData((app.municipios as any) ?? VAZIO);
	});

	$effect(() => {
		if (!pronto || !map) return;
		const pts = (app.escolas ?? [])
			.filter((e) => e.lat != null && e.lng != null)
			.map((e) => ({
				type: 'Feature',
				geometry: { type: 'Point', coordinates: [e.lng, e.lat] },
				properties: { i: e.i, n: e.n, d: e.d, s: e.s }
			}));
		(map.getSource('escolas') as GeoJSONSource).setData({ type: 'FeatureCollection', features: pts } as any);
	});

	// cores e opacidades conforme filtro / nível
	$effect(() => {
		if (!pronto || !map) return;
		const cor = corExpr();
		const uf = app.uf;
		if (uf) {
			map.setPaintProperty('mun-fill', 'fill-color', cor);
			map.setPaintProperty('estados-fill', 'fill-color', SEM_DADOS);
			map.setPaintProperty('estados-fill', 'fill-opacity', ['case', ['==', ['get', 'uf'], uf], 0, 0.55]);
		} else {
			map.setPaintProperty('estados-fill', 'fill-color', cor);
			map.setPaintProperty('estados-fill', 'fill-opacity', 0.92);
		}
		map.setLayoutProperty('mun-fill', 'visibility', uf ? 'visible' : 'none');
		map.setLayoutProperty('mun-line', 'visibility', uf ? 'visible' : 'none');
		map.setPaintProperty('mun-fill', 'fill-opacity', app.municipio ? ['case', ['==', ['get', 'id'], app.municipio.id], 0.08, 0.75] : 0.94);
		map.setPaintProperty('estados-line', 'line-opacity', uf ? ['case', ['==', ['get', 'uf'], uf], 1, 0.35] : 1);
		map.setFilter('mun-sel', ['==', ['get', 'id'], app.municipio?.id ?? -1]);
	});

	// enquadramento
	$effect(() => {
		if (!pronto || !map) return;
		const uf = app.uf;
		const mun = app.municipio;
		const municipios = app.municipios;
		if (mun && municipios) {
			const f = municipios.features.find((f) => f.properties.id === mun.id);
			if (f) enquadrar(bbox(f.geometry), 13);
		} else if (uf && app.estados) {
			const f = app.estados.features.find((f) => f.properties.uf === uf);
			if (f) enquadrar(bbox(f.geometry), 9);
		} else {
			enquadrar(BRASIL_BOUNDS, 5);
		}
	});

	// escola em foco
	let focoAnterior: string | null = null;
	$effect(() => {
		if (!pronto || !map) return;
		const inep = app.escolaFoco;
		if (focoAnterior) map.setFeatureState({ source: 'escolas', id: focoAnterior }, { foco: false });
		focoAnterior = inep;
		if (!inep) return;
		map.setFeatureState({ source: 'escolas', id: inep }, { foco: true });
		const e = app.escolas?.find((x) => x.i === inep);
		if (e?.lat != null && e.lng != null) {
			map.easeTo({ center: [e.lng, e.lat], zoom: Math.max(map.getZoom(), 14), padding: padding(), duration: 700 });
		}
	});

	onMount(() => {
		let destruido = false;
		let ro: ResizeObserver;
		(async () => {
			const [maplibregl, worker] = await Promise.all([
				import('maplibre-gl'),
				// o MapLibre v6 carrega o worker por URL relativa, que o Vite não empacota sozinho
				import('maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url')
			]);
			maplibregl.setWorkerUrl(worker.default);
			if (destruido) return;
			const m = new maplibregl.Map({
				container,
				style: ESTILO_BASE,
				bounds: BRASIL_BOUNDS,
				fitBoundsOptions: { padding: 40 },
				attributionControl: { compact: true },
				dragRotate: false,
				pitchWithRotate: false,
				minZoom: 2.5,
				maxZoom: 17
			});
			map = m;
			m.touchZoomRotate.disableRotation();
			m.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'bottom-right');

			const irParaFallback = () => {
				if (usandoFallback || destruido) return;
				usandoFallback = true;
				pronto = false;
				m.setStyle(FALLBACK, { diff: false });
			};
			// se o mapa base não responder, os dados continuam aparecendo sobre um fundo liso
			const timer = setTimeout(() => !pronto && irParaFallback(), 7000);
			let estiloCarregou = false;
			m.on('error', (e: any) => {
				console.warn('[mapa]', e?.error?.message ?? e);
				// erro antes do estilo carregar = mapa base fora do ar (erros de tiles depois disso são ignorados)
				if (!estiloCarregou) irParaFallback();
			});
			m.on('style.load', () => {
				estiloCarregou = true;
				clearTimeout(timer);
				pronto = false;
				adicionarCamadas(m);
			});
			m.on('mousemove', aoMover);
			m.on('mouseout', () => {
				setHover(null);
				tooltip = null;
			});
			m.on('click', aoClicar);

			ro = new ResizeObserver(() => m.resize());
			ro.observe(container);
		})();
		return () => {
			destruido = true;
			ro?.disconnect();
			map?.remove();
		};
	});

	let tituloLegenda = $derived(
		`${app.filtro === 'Todas' ? 'Escolas' : `Rede ${app.filtro.toLowerCase()}`} por ${app.uf ? 'município' : 'estado'}`
	);
</script>

<div class="relative h-full w-full">
	<div class="absolute inset-0">
		<div bind:this={container} class="h-full w-full" role="application" aria-label="Mapa de escolas"></div>
	</div>

	{#if tooltip}
		<div
			class="pointer-events-none absolute z-20 max-w-64 rounded-md border border-line bg-panel/95 px-3 py-2 shadow-xl backdrop-blur-sm"
			style="left:{tooltip.x + 14}px; top:{tooltip.y + 14}px"
		>
			<p class="font-display text-sm leading-tight font-semibold text-chalk">{tooltip.titulo}</p>
			<p class="mt-0.5 text-xs text-muted">{tooltip.linha}</p>
		</div>
	{/if}

	{#if legenda.length}
		<div class="legenda absolute bottom-6 left-4 z-10 hidden rounded-lg border border-line bg-panel/90 p-3 backdrop-blur-sm md:block">
			<p class="mb-2 text-xs font-medium text-muted">{tituloLegenda}</p>
			<ul class="flex flex-col gap-1">
				{#each legenda as item, k (k)}
					<li class="flex items-center gap-2 text-xs text-chalk/90 tabular-nums">
						<span class="h-3 w-5 rounded-[3px] border border-black/30" style="background:{item.cor}"></span>
						{item.rotulo}
					</li>
				{/each}
			</ul>
			{#if app.escolas}
				<div class="mt-3 border-t border-line pt-2">
					<p class="mb-1.5 text-xs font-medium text-muted">Pontos: rede de ensino</p>
					<div class="grid grid-cols-2 gap-x-3 gap-y-1">
						{#each DEPENDENCIAS as d}
							<span class="flex items-center gap-1.5 text-xs text-chalk/90">
								<span class="h-2.5 w-2.5 rounded-full" style="background:{COR_DEP[d]}"></span>{d}
							</span>
						{/each}
						<span class="col-span-2 flex items-center gap-1.5 text-xs text-chalk/70">
							<span class="h-2.5 w-2.5 rounded-full border border-chalk/70"></span>Paralisada
						</span>
					</div>
				</div>
			{/if}
		</div>
	{/if}

	{#if app.carregando}
		<div class="absolute top-20 left-1/2 z-10 -translate-x-1/2 rounded-full border border-line bg-panel/90 px-4 py-1.5 text-xs text-muted">
			Carregando municípios…
		</div>
	{/if}

	{#if usandoFallback}
		<p class="absolute right-14 bottom-2 z-10 rounded bg-panel/80 px-2 py-1 text-[11px] text-muted">
			Mapa base indisponível — exibindo só os dados
		</p>
	{/if}
</div>

<style>
	:global(.maplibregl-ctrl-group) {
		background: var(--color-panel) !important;
		border: 1px solid var(--color-line);
		box-shadow: none !important;
	}
	:global(.maplibregl-ctrl-group button + button) {
		border-top-color: var(--color-line) !important;
	}
	:global(.maplibregl-ctrl-icon) {
		filter: invert(0.9);
	}
	:global(.maplibregl-ctrl-attrib) {
		background: rgb(18 27 24 / 0.8) !important;
		color: var(--color-muted);
	}
	:global(.maplibregl-ctrl-attrib a) {
		color: var(--color-muted) !important;
	}
	:global(.maplibregl-ctrl-attrib-button) {
		filter: invert(0.8);
	}
</style>
