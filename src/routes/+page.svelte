<script lang="ts">
	import { onMount } from 'svelte';
	import { app } from '$lib/app.svelte';
	import MapView from '../components/MapView.svelte';
	import Sidebar from '../components/Sidebar.svelte';
	import Busca from '../components/Busca.svelte';
	import MunicipioPanel from '../components/MunicipioPanel.svelte';

	let folhaAberta = $state(false); // mobile: bottom sheet expandida

	onMount(() => {
		app.init();
	});

	$effect(() => {
		// no celular, abrir um município expande a folha
		if (app.municipio) folhaAberta = true;
	});

	function teclas(e: KeyboardEvent) {
		if (e.key !== 'Escape' || (e.target as HTMLElement).tagName === 'INPUT') return;
		if (app.escolaFoco) app.escolaFoco = null;
		else if (app.municipio) app.limparMunicipio();
		else if (app.uf) app.voltarBrasil();
	}
</script>

<svelte:head>
	<title>{app.municipio ? `${app.municipio.name} (${app.uf}) — ` : app.nomeUF ? `${app.nomeUF} — ` : ''}Escolas do Brasil</title>
	<meta name="description" content="Mapa das escolas de todos os municípios do Brasil, com dados do INEP." />
</svelte:head>

<svelte:window onkeydown={teclas} />

<div class="layout h-dvh w-screen overflow-hidden bg-board text-chalk" class:com-painel={!!app.municipio}>
	<!-- coluna esquerda (desktop) / folha inferior (mobile) -->
	<aside
		class="folha z-20 flex flex-col border-line bg-panel md:border-r"
		class:aberta={folhaAberta}
		class:oculta-mobile={!!app.municipio}
		aria-label="Resumo e ranking"
	>
		<button class="alca md:hidden" onclick={() => (folhaAberta = !folhaAberta)} aria-label={folhaAberta ? 'Recolher painel' : 'Expandir painel'}>
			<span></span>
		</button>
		<header class="hidden items-center gap-3 border-b border-line px-5 py-4 md:flex">
			<svg class="h-7 w-7 shrink-0" viewBox="0 0 28 28" aria-hidden="true">
				<rect width="28" height="28" rx="6" fill="#24342F" />
				<path d="M7 19.5 14 8l7 11.5" fill="none" stroke="#F3D35B" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
				<path d="M10.2 15h7.6" stroke="#ECE9DF" stroke-width="2" stroke-linecap="round" />
			</svg>
			<div>
				<p class="font-display text-[15px] leading-tight font-semibold">Escolas do Brasil</p>
				<p class="text-xs text-faint">Cadastro de escolas do INEP</p>
			</div>
		</header>
		<div class="min-h-0 flex-1 overflow-y-auto">
			<Sidebar />
		</div>
	</aside>

	<main class="relative h-full min-w-0">
		<MapView />

		<div class="pointer-events-none absolute inset-x-0 top-0 z-10 flex flex-col gap-2 p-3 md:flex-row md:items-start md:gap-3 md:p-4">
			<nav class="pointer-events-auto order-2 flex items-center gap-1 self-start rounded-lg border border-line bg-panel/95 px-1 py-1 text-sm shadow-lg shadow-black/30 backdrop-blur md:order-1" aria-label="Navegação">
				<button
					onclick={() => app.voltarBrasil()}
					class="cursor-pointer rounded-md px-2.5 py-1 {app.uf ? 'text-muted hover:bg-raised hover:text-chalk' : 'font-medium text-chalk'}"
				>
					Brasil
				</button>
				{#if app.uf}
					<span class="text-faint" aria-hidden="true">/</span>
					<button
						onclick={() => app.limparMunicipio()}
						class="cursor-pointer rounded-md px-2.5 py-1 {app.municipio ? 'text-muted hover:bg-raised hover:text-chalk' : 'font-medium text-chalk'}"
					>
						{app.nomeUF}
					</button>
				{/if}
				{#if app.municipio}
					<span class="text-faint" aria-hidden="true">/</span>
					<span class="max-w-40 truncate px-2.5 py-1 font-medium text-chalk">{app.municipio.name}</span>
				{/if}
			</nav>
			<div class="pointer-events-auto order-1 w-full md:order-2 md:ml-auto md:w-80">
				<Busca />
			</div>
		</div>
	</main>

	{#if app.municipio}
		<aside class="painel z-20 border-line bg-panel md:border-l" aria-label="Escolas do município">
			<MunicipioPanel />
		</aside>
	{/if}
</div>

<style>
	.layout {
		display: grid;
		grid-template-rows: minmax(0, 1fr);
		grid-template-columns: 360px minmax(0, 1fr);
	}
	.layout.com-painel {
		grid-template-columns: 360px minmax(0, 1fr) 420px;
	}
	@media (max-width: 1180px) {
		.layout.com-painel {
			grid-template-columns: 0 minmax(0, 1fr) 420px;
		}
		.layout.com-painel .folha {
			display: none;
		}
	}

	.alca {
		display: none;
		justify-content: center;
		padding: 10px 0 6px;
		cursor: pointer;
	}
	.alca span {
		width: 40px;
		height: 4px;
		border-radius: 2px;
		background: var(--color-line);
	}

	/* celular: mapa em tela cheia + folhas inferiores */
	@media (max-width: 767px) {
		.layout,
		.layout.com-painel {
			display: block;
			position: relative;
		}
		main {
			position: absolute;
			inset: 0;
		}
		.folha,
		.painel {
			position: absolute;
			inset: auto 0 0 0;
			border-radius: 16px 16px 0 0;
			border-top: 1px solid var(--color-line);
			box-shadow: 0 -12px 40px rgb(0 0 0 / 0.45);
			transition: height 300ms ease;
		}
		.alca {
			display: flex;
		}
		.folha {
			height: 40dvh;
		}
		.folha.aberta {
			height: 82dvh;
		}
		.folha.oculta-mobile {
			display: none;
		}
		.painel {
			height: 72dvh;
		}
	}
</style>
