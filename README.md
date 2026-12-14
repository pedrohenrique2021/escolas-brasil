# Escolas Brasil

Mapa interativo das escolas de todos os municípios do Brasil, com dados do INEP.
Navegue do país inteiro até cada escola: Brasil → estado → município → escola.

![screenshot](static/data/screenshot.png)

## O que dá pra fazer

- Mapa coroplético do Brasil por estado e, ao entrar num estado, por município
- Colorir o mapa por rede de ensino (municipal, estadual, federal, privada)
- Buscar qualquer um dos 5.570 municípios (atalho `/`)
- Ver as escolas de um município como pontos no mapa, coloridos por rede, com as paralisadas vazadas
- Filtrar a lista por rede, nome, bairro ou só escolas em funcionamento
- Compartilhar o link de um estado ou município (`/#/SP/3550308`)
- Layout responsivo: no celular, o painel vira uma folha inferior

## Stack

SvelteKit · Svelte 5 (runes) · TypeScript · MapLibre GL · Tailwind CSS v4 · Python + mapshaper para os dados

O mapa base é o estilo `dark` do [OpenFreeMap](https://openfreemap.org), gratuito e sem chave de API.
Se ele ficar fora do ar, o mapa continua mostrando os dados sobre um fundo liso.

## Rodando localmente

```bash
npm install
npm run dev
```

## Dados

Os arquivos em `static/data/v2/` são gerados a partir do CSV do INEP e da malha municipal:

```bash
npm install          # instala o mapshaper, usado para simplificar a geometria
cd scripts
python data.py
```

| Arquivo | Conteúdo |
| --- | --- |
| `resumo.json` | totais do Brasil e de cada UF, por rede |
| `estados.json` | contorno dos 27 estados (~130 KB) |
| `uf/<Estado>.json` | municípios do estado com contagens (até ~500 KB) |
| `escolas/<id>.json` | escolas de um município, carregadas só ao abrir o município |
| `busca.json` | índice de todos os municípios para a busca |

As entradas ficam em `scripts/raw-data/` (`escolas.csv` e `geojson/`), fora de `static/`, para não irem para o deploy.

### Limitações conhecidas

- A malha municipal é anterior a 2013: Mojuí dos Campos (PA), Balneário Rincão e Pescaria Brava (SC),
  Pinto Bandeira (RS), Paraíso das Águas (MS) e Nazária (PI) não têm contorno próprio (117 escolas ficam de fora).
- Cerca de 25% das escolas não têm coordenadas no cadastro; elas aparecem na lista, mas não no mapa.

## Fonte

Cadastro de escolas do INEP — Instituto Nacional de Estudos e Pesquisas Educacionais Anísio Teixeira.
