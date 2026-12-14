<script lang="ts">
	import { num, normalizar } from '$lib/format';

	type Item = { key: string | number; nome: string; valor: number; extra?: string };
	let {
		itens,
		titulo,
		placeholder,
		selecionado = null,
		onPick
	}: {
		itens: Item[];
		titulo: string;
		placeholder: string;
		selecionado?: string | number | null;
		onPick: (key: any) => void;
	} = $props();

	type Ordem = 'desc' | 'asc' | 'az';
	let ordem = $state<Ordem>('desc');
	let termo = $state('');
	let limite = $state(40);

	const ORDENS: { id: Ordem; rotulo: string }[] = [
		{ id: 'desc', rotulo: 'Mais' },
		{ id: 'asc', rotulo: 'Menos' },
		{ id: 'az', rotulo: 'A–Z' }
	];

	let lista = $derived.by(() => {
		const t = normalizar(termo.trim());
		const base = t ? itens.filter((i) => normalizar(i.nome).includes(t)) : [...itens];
		if (ordem === 'az') base.sort((a, b) => a.nome.localeCompare(b.nome, 'pt-BR'));
		else base.sort((a, b) => (ordem === 'desc' ? b.valor - a.valor : a.valor - b.valor));
		return base;
	});
	let maximo = $derived(Math.max(1, ...itens.map((i) => i.valor)));

	$effect(() => {
		// volta a paginação ao trocar de lista
		itens;
		limite = 40;
	});
</script>

<section class="flex min-h-0 flex-col">
	<div class="flex items-center justify-between gap-2 px-5">
		<h2 class="font-display text-[15px] font-semibold text-chalk">{titulo}</h2>
		<div class="flex rounded-md border border-line p-0.5" role="group" aria-label="Ordenar">
			{#each ORDENS as o}
				<button
					onclick={() => (ordem = o.id)}
					aria-pressed={ordem === o.id}
					class="cursor-pointer rounded px-2 py-0.5 text-xs transition-colors {ordem === o.id ? 'bg-raised text-chalk' : 'text-faint hover:text-chalk'}"
				>
					{o.rotulo}
				</button>
			{/each}
		</div>
	</div>

	<div class="px-5 pt-3">
		<input
			bind:value={termo}
			{placeholder}
			class="w-full rounded-md border border-line bg-board px-3 py-2 text-sm text-chalk placeholder:text-faint focus:border-giz/60 focus:outline-none"
		/>
	</div>

	<ol class="mt-2 flex flex-col px-3 pb-4">
		{#each lista.slice(0, limite) as item, i (item.key)}
			{@const ativo = item.key === selecionado}
			<li>
				<button
					onclick={() => onPick(item.key)}
					class="relative grid w-full cursor-pointer grid-cols-[26px_1fr_auto] items-center gap-2 rounded-md px-2 py-2 text-left transition-colors
						{ativo ? 'bg-raised' : 'hover:bg-raised/60'}"
				>
					<span class="text-xs text-faint tabular-nums">{ordem === 'az' ? '' : i + 1}</span>
					<span class="min-w-0">
						<span class="block truncate text-sm {ativo ? 'text-giz' : 'text-chalk'}">{item.nome}</span>
						<span class="mt-1 block h-1 overflow-hidden rounded-full bg-board">
							<span class="block h-full rounded-full bg-giz/70" style="width:{(item.valor / maximo) * 100}%"></span>
						</span>
					</span>
					<span class="pl-2 text-right">
						<span class="font-display block text-sm text-chalk tabular-nums">{num(item.valor)}</span>
						{#if item.extra}<span class="block text-[11px] text-faint">{item.extra}</span>{/if}
					</span>
				</button>
			</li>
		{:else}
			<li class="px-2 py-6 text-center text-sm text-faint">Nada encontrado para “{termo}”.</li>
		{/each}
	</ol>
	{#if lista.length > limite}
		<button
			onclick={() => (limite += 60)}
			class="mx-5 mb-5 cursor-pointer rounded-md border border-line py-2 text-sm text-muted hover:bg-raised hover:text-chalk"
		>
			Mostrar mais {Math.min(60, lista.length - limite)} de {num(lista.length - limite)}
		</button>
	{/if}
</section>
