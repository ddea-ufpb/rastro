# Fonte e recorte (Etapa 1 · Sarah · módulo `consulta`)

**Recorte:** emendas federais destinadas a municípios da PB, com valor e estado de execução, uma
linha por objeto declarado (convênio ou plano de ação de transferência especial). O texto do
objeto é o que a Etapa 2 classifica.

| Item | Valor |
| :-- | :-- |
| Fonte | Portal da Transparência (CGU), emendas parlamentares, "arquivo único" |
| URL | `https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares/UNICO` (redireciona para `dadosabertos-download.cgu.gov.br/.../EmendasParlamentares.zip`) |
| Arquivos usados do zip | `EmendasParlamentares.csv`, `EmendasParlamentares_Convenios.csv`, `EmendasParlamentares_PlanodeTrabalhoTransferenciasEspeciais.csv` |
| Fonte auxiliar | IBGE, lista de municípios da PB: `https://servicodados.ibge.gov.br/api/v1/localidades/estados/25/municipios` |
| Data da coleta | 2026-12-01 (`Last-Modified` do zip: 27/11/2026 03:14 GMT; ETag e sha256 no manifesto) |
| Licença / termos | Dados abertos publicados por obrigação legal (LAI); acesso sem cadastro nem chave; citar a fonte. IBGE: API pública sem chave |
| Itens | 4 398 objetos da PB lidos → 3 090 no corpus, 1 308 descartados com motivo |
| Requisições | 2 por coleta (zip e IBGE), com 2 s entre elas; sem limite documentado |
| Dado pessoal | Nenhum: entes públicos e parlamentares (agentes públicos no exercício do mandato). Não uso o arquivo de favorecidos, que tem pessoa física |

## Onde fica cada coisa

- `bruto/`: as linhas da PB de cada CSV, byte a byte como vieram (Windows-1252), com a data no
  nome, mais o manifesto (URL, cabeçalhos, sha256 do zip, contagens) e a lista do IBGE.
- `cache/`: o zip inteiro (47 MB), fora do git. Na máquina da Sarah é symlink para
  `/dados/rastro/cache`.
- `corpus.jsonl`, `descartes.jsonl`: gerados por `python3 coletor.py`, que lê só o `bruto/`
  (funciona sem rede). `python3 coletor.py --baixar` baixa de novo e grava um bruto novo datado.

## Sobreposição com os colegas

- João Vitor (`nucleo`) usa o mesmo `EmendasParlamentares.csv`, mas o item dele é a **mudança
  entre dois lotes**; o meu é o **objeto** da emenda num município.
- João Rafael (`ingestao`) usa `PorFavorecido.csv` (quem recebeu); eu não uso esse arquivo.
