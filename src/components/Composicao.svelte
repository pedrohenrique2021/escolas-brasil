<script lang="ts">
	import { app } from '$lib/app.svelte';
	import { COR_DEP, DEPENDENCIAS, type Dependencia } from '$lib/config';
	import { num, pct } from '$lib/format';

	/** Barra de composição por rede — cada linha também é o filtro do mapa */
	let { dep, total }: { dep: Record<Dependencia, number>; total: number } = $props();

	function alternar(d: Dependencia) {
		app.filtro = app.filtro === d ? 'Todas' : d;
	}
</script>

<div>
	<div class="flex h-2.5 w-full overflow-hidden rounded-full bg-raised" aria-hidden="true">
		{#each DEPENDENCIAS as d}
			<span
				class="h-full transition-opacity duration-300"
				style="width:{total ? (dep[d] / total) * 100 : 0}%; background:{COR_DEP[d]}; opacity:{app.filtro === 'Todas' || app.filtro === d ? 1 : 0.2}"
			></span>
		{/each}
	</div>

	<ul class="mt-3 flex flex-col gap-0.5" aria-label="Filtrar mapa por rede de ensino">
		{#each DEPENDENCIAS as d}
			{@const ativo = app.filtro === d}
			<li>
				<button
					onclick={() => alternar(d)}
					aria-pressed={ativo}
					class="group grid w-full cursor-pointer grid-cols-[12px_1fr_auto_44px] items-center gap-2.5 rounded-md px-2 py-1.5 text-left text-sm transition-colors
						{ativo ? 'bg-raised' : 'hover:bg-raised/60'}
						{app.filtro !== 'Todas' && !ativo ? 'opacity-50' : ''}"
				>
					<span class="h-3 w-3 rounded-sm" style="background:{COR_DEP[d]}"></span>
					<span class="text-chalk">{d}</span>
					<span class="font-display text-chalk tabular-nums">{num(dep[d])}</span>
					<span class="text-right text-xs text-faint tabular-nums">{pct(dep[d], total)}</span>
				</button>
			</li>
		{/each}
	</ul>
	<p class="mt-2 px-2 text-xs text-faint">
		{app.filtro === 'Todas' ? 'Clique numa rede para colorir o mapa só por ela.' : 'Clique de novo para voltar a todas as redes.'}
	</p>
</div>
