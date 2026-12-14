<script lang="ts">
	import { app } from '$lib/app.svelte';
	import { num, normalizar } from '$lib/format';
	import type { ItemBusca } from '$lib/types';

	let termo = $state('');
	let aberto = $state(false);
	let ativo = $state(0);
	let input: HTMLInputElement;

	// índice normalizado, montado uma vez
	let indice = $derived(app.busca.map((b) => [normalizar(b[1]), b] as const));

	let resultados = $derived.by((): ItemBusca[] => {
		const t = normalizar(termo.trim());
		if (t.length < 2) return [];
		const comeca: ItemBusca[] = [];
		const contem: ItemBusca[] = [];
		for (const [n, b] of indice) {
			if (n.startsWith(t)) comeca.push(b);
			else if (n.includes(t)) contem.push(b);
			if (comeca.length >= 8) break;
		}
		return [...comeca, ...contem].slice(0, 8);
	});

	$effect(() => {
		resultados;
		ativo = 0;
	});

	function escolher(b: ItemBusca) {
		app.selecionarMunicipio(b[0], b[2]);
		termo = '';
		aberto = false;
		input.blur();
	}

	function teclado(e: KeyboardEvent) {
		if (e.key === 'ArrowDown') {
			ativo = Math.min(ativo + 1, resultados.length - 1);
			e.preventDefault();
		} else if (e.key === 'ArrowUp') {
			ativo = Math.max(ativo - 1, 0);
			e.preventDefault();
		} else if (e.key === 'Enter' && resultados[ativo]) {
			escolher(resultados[ativo]);
		} else if (e.key === 'Escape') {
			termo = '';
			input.blur();
		}
	}

	function atalho(e: KeyboardEvent) {
		const alvo = e.target as HTMLElement;
		if (e.key === '/' && !['INPUT', 'TEXTAREA'].includes(alvo.tagName)) {
			e.preventDefault();
			input.focus();
		}
	}
</script>

<svelte:window onkeydown={atalho} />

<div class="relative w-full">
	<svg class="pointer-events-none absolute top-1/2 left-3 z-10 h-4 w-4 -translate-y-1/2 text-faint" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
		<circle cx="9" cy="9" r="6" /><path d="m14 14 4 4" stroke-linecap="round" />
	</svg>
	<input
		bind:this={input}
		bind:value={termo}
		onfocus={() => (aberto = true)}
		onblur={() => setTimeout(() => (aberto = false), 150)}
		onkeydown={teclado}
		role="combobox"
		aria-expanded={aberto && resultados.length > 0}
		aria-controls="busca-resultados"
		aria-autocomplete="list"
		placeholder="Buscar qualquer município do Brasil"
		class="w-full rounded-lg border border-line bg-panel/95 py-2.5 pr-10 pl-9 text-sm text-chalk shadow-lg shadow-black/30 backdrop-blur placeholder:text-faint focus:border-giz/60 focus:outline-none"
	/>
	<kbd class="pointer-events-none absolute top-1/2 right-3 hidden -translate-y-1/2 rounded border border-line px-1.5 text-[11px] text-faint md:block">/</kbd>

	{#if aberto && resultados.length}
		<ul id="busca-resultados" role="listbox" class="absolute z-30 mt-1.5 w-full overflow-hidden rounded-lg border border-line bg-panel shadow-2xl shadow-black/40">
			{#each resultados as b, i (b[0])}
				<li role="option" aria-selected={i === ativo}>
					<button
						onmousedown={(e) => e.preventDefault()}
						onclick={() => escolher(b)}
						onmouseenter={() => (ativo = i)}
						class="flex w-full cursor-pointer items-center justify-between gap-3 px-3 py-2.5 text-left {i === ativo ? 'bg-raised' : ''}"
					>
						<span class="truncate text-sm text-chalk">
							{b[1]} <span class="text-faint">{b[2]}</span>
						</span>
						<span class="shrink-0 text-xs text-muted tabular-nums">{num(b[3])} escolas</span>
					</button>
				</li>
			{/each}
		</ul>
	{:else if aberto && termo.trim().length >= 2}
		<p class="absolute z-30 mt-1.5 w-full rounded-lg border border-line bg-panel px-3 py-2.5 text-sm text-faint">
			Nenhum município com “{termo}”.
		</p>
	{/if}
</div>
