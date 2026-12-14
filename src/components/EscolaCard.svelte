<script lang="ts">
	import { app } from '$lib/app.svelte';
	import { COR_DEP } from '$lib/config';
	import { nomeEscola } from '$lib/format';
	import type { Escola } from '$lib/types';

	let { escola }: { escola: Escola } = $props();
	let el: HTMLElement;

	let aberto = $derived(app.escolaFoco === escola.i);
	let etapas = $derived(escola.et ? escola.et.split(',').map((s) => s.trim()) : []);

	$effect(() => {
		if (aberto) el?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
	});

	function alternar() {
		app.escolaFoco = aberto ? null : escola.i;
	}

	const sim = (v?: string) => v?.toLowerCase() === 'sim';
</script>

<article bind:this={el} class="border-b border-line/70 {aberto ? 'bg-raised/70' : ''}">
	<button onclick={alternar} aria-expanded={aberto} class="flex w-full cursor-pointer gap-3 px-5 py-3 text-left hover:bg-raised/50">
		<span
			class="mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full"
			style={escola.s === 'paralisada' ? `border:1.5px solid ${COR_DEP[escola.d]}` : `background:${COR_DEP[escola.d]}`}
		></span>
		<span class="min-w-0 flex-1">
			<span class="block text-sm leading-snug text-chalk">{nomeEscola(escola.n)}</span>
			<span class="mt-0.5 block text-xs text-faint">
				{escola.d}{escola.l ? `, ${escola.l.toLowerCase()}` : ''}{escola.s === 'paralisada' ? ' — paralisada' : ''}
				{#if escola.lat == null}<span class="text-faint/70"> · sem localização no mapa</span>{/if}
			</span>
		</span>
		<svg class="mt-1 h-4 w-4 shrink-0 text-faint transition-transform {aberto ? 'rotate-180' : ''}" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
			<path d="m5 8 5 5 5-5" stroke-linecap="round" stroke-linejoin="round" />
		</svg>
	</button>

	{#if aberto}
		<div class="space-y-4 px-5 pb-5 pl-[42px] text-sm">
			{#if escola.r}
				<p class="rounded-md border border-amber-400/25 bg-amber-400/10 px-3 py-2 text-xs text-amber-200">{escola.r}</p>
			{/if}
			{#if escola.ld}
				<p class="rounded-md border border-sky-400/25 bg-sky-400/10 px-3 py-2 text-xs text-sky-200">{escola.ld}</p>
			{/if}

			{#if escola.e || escola.t}
				<div class="text-xs leading-relaxed text-muted">
					{#if escola.e}<p>{escola.e}</p>{/if}
					{#if escola.t}<p class="mt-1"><a class="text-chalk underline decoration-line underline-offset-2 hover:decoration-giz" href="tel:{escola.t.replace(/\D/g, '')}">{escola.t}</a></p>{/if}
				</div>
			{/if}

			<dl class="grid grid-cols-2 gap-x-4 gap-y-3 text-xs">
				<div><dt class="text-faint">Código INEP</dt><dd class="mt-0.5 text-chalk tabular-nums">{escola.i}</dd></div>
				<div><dt class="text-faint">Porte</dt><dd class="mt-0.5 text-chalk">{escola.p?.replace(' de escolarização', '') ?? 'Não informado'}</dd></div>
				{#if escola.cp}<div><dt class="text-faint">Categoria</dt><dd class="mt-0.5 text-chalk">{escola.cp}</dd></div>{/if}
				<div><dt class="text-faint">Conveniada ao poder público</dt><dd class="mt-0.5 {sim(escola.cv) ? 'text-emerald-300' : 'text-chalk'}">{escola.cv ?? 'Não informado'}</dd></div>
				<div><dt class="text-faint">Regulamentada</dt><dd class="mt-0.5 {sim(escola.rg) ? 'text-emerald-300' : 'text-chalk'}">{escola.rg ?? 'Não informado'}</dd></div>
			</dl>

			{#if etapas.length}
				<div>
					<p class="mb-1.5 text-xs text-faint">Etapas oferecidas</p>
					<ul class="flex flex-wrap gap-1.5">
						{#each etapas as e}
							<li class="rounded border border-line bg-board px-2 py-0.5 text-xs text-chalk">{e}</li>
						{/each}
					</ul>
				</div>
			{/if}
			{#if escola.o}
				<div>
					<p class="mb-1 text-xs text-faint">Outras ofertas</p>
					<p class="text-xs text-chalk">{escola.o}</p>
				</div>
			{/if}
		</div>
	{/if}
</article>
