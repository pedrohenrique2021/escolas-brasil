<script lang="ts">
	import { app, valor } from '$lib/app.svelte';
	import { num, pct } from '$lib/format';
	import Composicao from './Composicao.svelte';
	import Ranking from './Ranking.svelte';

	let escopo = $derived(app.uf ? app.resumo?.ufs[app.uf] : app.resumo?.brasil);

	let itens = $derived.by(() => {
		if (app.uf) {
			return (app.municipios?.features ?? []).map((f) => ({
				key: f.properties.id,
				nome: f.properties.name,
				valor: valor(f.properties, app.filtro)
			}));
		}
		return Object.entries(app.resumo?.ufs ?? {}).map(([uf, r]) => ({
			key: uf,
			nome: r.nome,
			valor: app.filtro === 'Todas' ? r.total : r.dep[app.filtro],
			extra: uf
		}));
	});

	let totalFiltrado = $derived(
		escopo ? (app.filtro === 'Todas' ? escopo.total : escopo.dep[app.filtro]) : 0
	);
</script>

<div class="flex h-full flex-col">
	{#if escopo}
		<section class="px-5 pt-5 pb-5">
			<p class="text-sm text-muted">
				{#if app.uf}
					{num(app.resumo?.ufs[app.uf]?.municipios)} municípios
				{:else}
					27 unidades da federação
				{/if}
			</p>
			<h1 class="font-display mt-1 text-[28px] leading-[1.1] font-semibold tracking-tight text-chalk">
				{app.nomeUF ?? 'Brasil'}
			</h1>

			<p class="mt-4 flex items-baseline gap-2">
				<span class="font-display text-4xl font-medium text-giz tabular-nums">{num(totalFiltrado)}</span>
				<span class="text-sm text-muted">
					{app.filtro === 'Todas' ? 'escolas' : `escolas da rede ${app.filtro.toLowerCase()}`}
				</span>
			</p>
			{#if escopo.paralisadas && app.filtro === 'Todas'}
				<p class="mt-1 text-xs text-faint">
					{num(escopo.paralisadas)} ({pct(escopo.paralisadas, escopo.total)}) estão paralisadas
				</p>
			{/if}

			<div class="mt-5">
				<Composicao dep={escopo.dep} total={escopo.total} />
			</div>
		</section>

		<div class="border-t border-line pt-4">
			{#key app.uf}
				<Ranking
					{itens}
					titulo={app.uf ? 'Municípios' : 'Estados'}
					placeholder={app.uf ? 'Filtrar municípios…' : 'Filtrar estados…'}
					selecionado={app.uf ? (app.municipio?.id ?? null) : null}
					onPick={(k) => (app.uf ? app.selecionarMunicipio(k) : app.selecionarUF(k))}
				/>
			{/key}
		</div>
	{:else if app.erro}
		<p class="p-5 text-sm text-rose-300">{app.erro}</p>
	{:else}
		<div class="space-y-3 p-5" aria-busy="true">
			<div class="h-4 w-24 animate-pulse rounded bg-raised"></div>
			<div class="h-8 w-40 animate-pulse rounded bg-raised"></div>
			<div class="h-10 w-48 animate-pulse rounded bg-raised"></div>
		</div>
	{/if}
</div>
