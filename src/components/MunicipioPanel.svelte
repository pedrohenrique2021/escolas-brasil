<script lang="ts">
	import { app } from '$lib/app.svelte';
	import { COR_DEP, DEPENDENCIAS, type Dependencia } from '$lib/config';
	import { num, normalizar } from '$lib/format';
	import EscolaCard from './EscolaCard.svelte';

	let rede = $state<Dependencia | 'Todas'>('Todas');
	let soAtivas = $state(false);
	let termo = $state('');
	let limite = $state(50);

	let m = $derived(app.municipio!);

	// reinicia filtros ao trocar de município
	$effect(() => {
		m.id;
		rede = 'Todas';
		soAtivas = false;
		termo = '';
		limite = 50;
	});

	let filtradas = $derived.by(() => {
		const t = normalizar(termo.trim());
		return (app.escolas ?? []).filter(
			(e) =>
				(rede === 'Todas' || e.d === rede) &&
				(!soAtivas || e.s === 'ativa') &&
				(!t || normalizar(e.n).includes(t) || normalizar(e.e ?? '').includes(t))
		);
	});

	// garante que a escola clicada no mapa esteja renderizada na lista
	$effect(() => {
		const foco = app.escolaFoco;
		if (!foco) return;
		const idx = filtradas.findIndex((e) => e.i === foco);
		if (idx === -1) {
			rede = 'Todas';
			soAtivas = false;
			termo = '';
		} else if (idx >= limite) limite = idx + 10;
	});
</script>

<div class="flex h-full flex-col">
	<header class="border-b border-line px-5 pt-5 pb-4">
		<div class="flex items-start justify-between gap-3">
			<div>
				<p class="text-sm text-muted">{app.nomeUF}</p>
				<h2 class="font-display mt-0.5 text-2xl leading-tight font-semibold text-chalk">{m.name}</h2>
			</div>
			<button
				onclick={() => app.limparMunicipio()}
				class="-mr-2 cursor-pointer rounded-md p-2 text-muted hover:bg-raised hover:text-chalk"
				aria-label="Fechar município"
			>
				<svg class="h-5 w-5" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2"><path d="m5 5 10 10M15 5 5 15" stroke-linecap="round" /></svg>
			</button>
		</div>

		<p class="mt-3 flex items-baseline gap-2">
			<span class="font-display text-3xl text-giz tabular-nums">{num(m.total)}</span>
			<span class="text-sm text-muted">escolas</span>
			{#if m.paralisadas}<span class="text-xs text-faint">· {num(m.paralisadas)} paralisadas</span>{/if}
		</p>

		<div class="mt-4 flex flex-wrap gap-1.5" role="group" aria-label="Filtrar por rede">
			<button
				onclick={() => (rede = 'Todas')}
				aria-pressed={rede === 'Todas'}
				class="cursor-pointer rounded-full border px-3 py-1 text-xs transition-colors {rede === 'Todas' ? 'border-chalk/60 bg-chalk text-board' : 'border-line text-muted hover:text-chalk'}"
			>
				Todas
			</button>
			{#each DEPENDENCIAS as d}
				{@const qtd = (m as any)[`dep_${d}`] as number}
				{#if qtd}
					<button
						onclick={() => (rede = rede === d ? 'Todas' : d)}
						aria-pressed={rede === d}
						class="flex cursor-pointer items-center gap-1.5 rounded-full border px-3 py-1 text-xs transition-colors {rede === d ? 'border-transparent text-board' : 'border-line text-muted hover:text-chalk'}"
						style={rede === d ? `background:${COR_DEP[d]}` : ''}
					>
						{#if rede !== d}<span class="h-2 w-2 rounded-full" style="background:{COR_DEP[d]}"></span>{/if}
						{d} <span class="tabular-nums opacity-70">{num(qtd)}</span>
					</button>
				{/if}
			{/each}
		</div>

		<div class="mt-3 flex items-center gap-3">
			<input
				bind:value={termo}
				placeholder="Nome ou bairro da escola"
				class="min-w-0 flex-1 rounded-md border border-line bg-board px-3 py-1.5 text-sm text-chalk placeholder:text-faint focus:border-giz/60 focus:outline-none"
			/>
			<label class="flex shrink-0 cursor-pointer items-center gap-2 text-xs text-muted select-none">
				<input type="checkbox" bind:checked={soAtivas} class="h-3.5 w-3.5 accent-[#F3D35B]" />
				Só em funcionamento
			</label>
		</div>
	</header>

	<div class="min-h-0 flex-1 overflow-y-auto">
		{#if !app.escolas}
			<div class="space-y-4 p-5" aria-busy="true">
				{#each [0, 1, 2, 3, 4] as i (i)}
					<div class="h-9 animate-pulse rounded bg-raised/70"></div>
				{/each}
			</div>
		{:else}
			<p class="px-5 pt-3 pb-1 text-xs text-faint">
				{filtradas.length === app.escolas.length ? `${num(filtradas.length)} escolas` : `${num(filtradas.length)} de ${num(app.escolas.length)} escolas`}
			</p>
			{#each filtradas.slice(0, limite) as escola (escola.i)}
				<EscolaCard {escola} />
			{:else}
				<p class="px-5 py-10 text-center text-sm text-faint">
					{app.escolas.length ? 'Nenhuma escola com esses filtros.' : 'O INEP não lista escolas para este município.'}
				</p>
			{/each}
			{#if filtradas.length > limite}
				<button
					onclick={() => (limite += 100)}
					class="m-5 w-[calc(100%-2.5rem)] cursor-pointer rounded-md border border-line py-2 text-sm text-muted hover:bg-raised hover:text-chalk"
				>
					Mostrar mais {num(Math.min(100, filtradas.length - limite))}
				</button>
			{/if}
		{/if}
	</div>
</div>
