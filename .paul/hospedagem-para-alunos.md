# Onde hospedar o Rastro: opções para o grupo decidir

**Para:** João Vitor Chaves, João Rafael e Sarah Araújo
**Data:** 2026-12-15 (preços e regras consultados neste dia)
**Bloqueia:** a URL pública do Rastro, no [plano 01.1-01](phases/01.1-hospedagem/01.1-01-PLAN.md). O resto da implementação continua.

## Resumo

- **Recomendação:** uma máquina virtual (VM) que rode o nosso `compose.yaml` como ele é. A mudança futura para o servidor do LAViD vira copiar o banco e trocar o endereço.
- **Primeira tentativa:** Azure for Students, que é grátis e sem cartão. Antes de escolher, um de vocês faz um [teste curto](#teste-do-azure), porque a conta pode não liberar uma região útil.
- **Se o teste falhar:** OVHcloud VPS-1, cerca de R$ 32 por mês, sem fidelidade. Se o custo tiver de ser zero, Oracle Always Free, com mais riscos.
- **Em paralelo:** o professor pode pedir um servidor à UFPB ou ao LAViD, que é o melhor destino permanente.

Nenhuma opção foi testada com uma conta real. Tudo aqui vem da documentação dos fornecedores, salvo onde está marcado como relato.

## O que precisamos

| Necessidade | Por quê |
|---|---|
| Rodar PostgreSQL 16, API e web | São os serviços do `compose.yaml`. Medimos cerca de 135 MB de RAM em repouso, com a carga diária incluída; 1 GB basta, com swap |
| Guardar o banco em disco permanente | A CGU só publica o arquivo atual: lote perdido não volta |
| Rodar uma carga por dia, às 04:00 | Ela baixa cerca de 47 MB |
| Receber só o que passou no CI | O deploy usa a imagem `sha-<commit>` que o CI aprovou, sem recompilar |
| HTTPS | O sistema vai ser público |

## Comparação

**Opções com VM: usam o nosso Compose sem mudança**

| Opção | Custo | Cartão | Duração | Servidor no Brasil | Principal risco |
|---|---|---|---|---|---|
| **A. Azure for Students** | R$ 0 | Não | 12 meses, renovável | Só se a conta liberar | Região bloqueada; a conta é de um aluno |
| **B. OVHcloud VPS-1** | ~R$ 32/mês | Forma de pagamento a confirmar | Enquanto pagar | Não (Canadá) | Alguém precisa pagar |
| **C. Oracle Always Free** | R$ 0 | Sim, de crédito | Sem prazo | São Paulo e Vinhedo | Máquina ociosa pode ser retomada |
| **D. Servidor da UFPB ou do LAViD** | R$ 0 | Não | Permanente | Sim | Depende do professor e de aprovação |

**Opções sem VM: exigem adaptar o deploy**

| Opção | Custo | Cartão | Dorme sem uso | Servidor no Brasil | Principal risco |
|---|---|---|---|---|---|
| **E. Google Cloud Run + Neon** | R$ 0 no uso baixo | Sim | Sim | São Paulo | Passar da franquia gera cobrança |
| **F. Render + Neon** | R$ 0 | A confirmar | Sim; leva ~1 min para acordar | Não (EUA) | Primeira visita lenta |
| **G. Northflank Sandbox** | R$ 0 | Sim | Não | América do Sul, a confirmar | O fornecedor não recomenda para produção |

## As opções em detalhe

### A. Azure for Students (recomendada, se passar no teste)

- US$ 100 por 12 meses, **sem cartão**, para estudante de graduação em tempo integral, com 18 anos ou mais. Professor não tem direito. [[1]](https://learn.microsoft.com/en-us/azure/education-hub/about-azure-for-students)
- Inclui 750 horas por mês de uma VM de 1 GB, o suficiente para ficar sempre ligada. [[2]](https://azure.microsoft.com/en-us/free/students)
- O IP e o disco saem do crédito. Pelo preço de tabela, dão de US$ 88 a US$ 98 por ano no Brasil e cerca de US$ 73 nos EUA. [[3]](https://prices.azure.com/api/retail/prices)
- Quando o crédito acaba, a conta é desativada, **sem cobrança**. [[4]](https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/azurestudents-subscription-disabled)
- **Risco principal:** segundo relatos, cada conta só libera de 3 a 5 regiões, que não dá para trocar. O Brasil aparece para alguns alunos, e um deles não conseguiu criar a VM mesmo assim. [[5]](https://learn.microsoft.com/en-us/answers/questions/5836257/cannot-create-a-vm-in-azure-for-students) [[6]](https://learn.microsoft.com/answers/a/12844708)
- O site depende da conta e da matrícula de uma pessoa.

### B. OVHcloud VPS-1 (paga, menor compromisso)

- 2 vCPU, 4 GB e 40 GB por US$ 5,35 por mês, sem fidelidade e com backup semanal. [[7]](https://www.ovhcloud.com/en/vps/) [[8]](https://ca.api.ovh.com/1.0/order/catalog/public/vps?ovhSubsidiary=WS)
- O valor em reais é estimativa nossa: dólar a R$ 5,74 mais IOF de 3,5%.
- Alternativa no Brasil: Hostinger KVM 1, 4 GB, R$ 29,99 por mês, mas com 24 meses pagos de uma vez (R$ 719,76) e renovação a R$ 59,99. Aceita Pix. [[9]](https://www.hostinger.com/br/servidor-vps)

### C. Oracle Always Free (grátis, mais arriscada)

- Sem prazo para acabar, com regiões em São Paulo e Vinhedo. Exige cartão de crédito. [[10]](https://www.oracle.com/cloud/free/faq/)
- Duas máquinas possíveis [[11]](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm):
  - x86 com 1 GB e 1/8 de CPU: roda as imagens atuais, mas é lenta;
  - ARM com 2 CPUs e 12 GB: sobra espaço, mas o CI teria de gerar imagens ARM também.
- **A Oracle pode retomar máquinas ociosas**, e o Rastro se encaixa na definição de ociosa. [[11]](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)
- Em junho de 2026 a franquia ARM caiu pela metade sem aviso, e há relatos de contas encerradas sem explicação. [[12]](https://infoq.com/news/2026/07/oracle-cloud-free-tier-limits/) [[13]](https://forums.oracle.com/ords/apexds/post/free-tenancy-terminated-without-any-warning-1153)
- Só serve com cópia do banco fora da Oracle.

### D. Servidor da UFPB ou do LAViD (melhor destino permanente)

- A STI oferece servidor, DNS, firewall e certificado. **Só professor ou técnico pode pedir.** As metas são de 10 dias úteis para servidor e DNS e 3 para firewall e certificado. [[14]](https://suporte.sti.ufpb.br/suporte/sti/servicos/gor-04/) [[15]](https://suporte.sti.ufpb.br/suporte/sti/servicos/gor-02/)
- O gestor da unidade que adota o sistema responde por operação, segurança e dados pessoais. [[16]](https://conhecimento.sti.ufpb.br/books/nao-compete-a-sti/page/desenvolvimento-e-manutencao-de-sistemas-de-terceiros)
- Não achamos regra pública sobre Docker. É preciso perguntar.
- Se o SSH não aceitar conexão de fora, o servidor passa a buscar a versão aprovada, em vez de o GitHub entrar nele. O resto não muda.

### E. Google Cloud Run + Neon

- A API e a web rodam no Cloud Run e o banco no Neon, ambos em São Paulo. A carga diária vira uma tarefa agendada. [[17]](https://cloud.google.com/run/pricing) [[18]](https://neon.com/docs/introduction/regions)
- Guarda cada versão publicada e volta para a anterior com um comando. [[19]](https://docs.cloud.google.com/run/docs/rollouts-rollbacks-traffic-migration)
- O Neon grátis não pede cartão e dá 1 GB por projeto. Hoje o banco com um lote ocupa 9 MB, mas cada arquivo novo da CGU soma mais um lote. [[20]](https://neon.com/pricing)
- Exige trocar Compose, segredos e criação de papéis do banco por equivalentes do Google e do Neon. É trabalho que não serve ao LAViD.

### F. Render + Neon

- A mais simples de configurar sem VM, boa para demonstração. O serviço dorme após 15 minutos sem acesso e leva cerca de 1 minuto para acordar. [[21]](https://render.com/docs/free)
- A carga diária rodaria no GitHub Actions, que pode atrasar ou pular execuções. [[22]](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)
- O banco gratuito do próprio Render expira em 30 dias, por isso o Neon. [[21]](https://render.com/docs/free)

### G. Northflank Sandbox

- Dá 2 serviços, 1 banco e 2 tarefas, exatamente o que usamos, e não dorme. [[23]](https://northflank.com/pricing)
- O fornecedor diz para não usar em produção. [[24]](https://northflank.com/docs/v1/application/billing/pricing-on-northflank)
- Falta confirmar se o banco deixa criar os nossos papéis. Sem isso, não serve.

## Descartadas

| Opção | Motivo |
|---|---|
| Crédito da DigitalOcean no GitHub Student Pack | Acabou em 31/07/2026, e os créditos já resgatados expiraram. [[25]](https://github.com/orgs/community/discussions/201240) |
| AWS, plano gratuito | Dura no máximo 6 meses. [[26]](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html) |
| Google e2-micro | Só nos EUA, e o IP é cobrado: cerca de US$ 3,65 por mês, com cartão. [[27]](https://docs.cloud.google.com/free/docs/free-cloud-features) |
| Hetzner | Os planos baratos estão indisponíveis. [[28]](https://www.hetzner.com/cloud/cost-optimized/) |
| Vercel e Netlify | Recompilam a web, então não publicam a imagem que o CI testou |
| Fly.io | Passou de US$ 5 no mês, cobra o mês inteiro. [[29]](https://docs.fly.io/about/free-plan) |
| Railway grátis | Não tem agendamento e só aceita imagem pública. [[30]](https://docs.railway.com/pricing/free-plan) |
| Runner do GitHub no nosso servidor | O GitHub desaconselha em repositório público. [[31]](https://docs.github.com/en/actions/reference/security/secure-use) |

## Como fica o deploy

1. O PR é aprovado e entra na `main`.
2. O CI roda. Se falhar, nada é publicado.
3. Com o CI verde, as imagens vão para o GHCR com a etiqueta do commit. **Até aqui já funciona hoje.**
4. O GitHub manda o servidor instalar exatamente aquele commit.
5. O servidor copia o banco, aplica a migração, sobe a versão e testa. Se o teste falhar, volta para as imagens anteriores.

Nas opções A, B e C, o passo 4 é por SSH, com uma chave que só executa o deploy. Na D pode ser por busca. Nas E, F e G, é um comando da plataforma, e os passos 4 e 5 precisam ser reescritos.

## Teste do Azure

Quem tiver matrícula em tempo integral e 18 anos ou mais:

1. Ative a conta em <https://azure.microsoft.com/free/students> com o e-mail da universidade. **Não informe cartão nem mude para o plano pago.**
2. No portal, abra **Policy > Assignments** e anote as regiões de *Allowed resource deployment regions*.
3. No Cloud Shell, rode para cada região, trocando `brazilsouth`:

   ```bash
   az vm list-skus --location brazilsouth --size Standard_B2ats_v2 --all --output table
   ```

   A coluna *Restrictions* com `None` indica que a VM está liberada.
4. Responda a H-02 com as regiões e o resultado. Não crie a VM ainda e **não publique senha, chave ou número da assinatura**.

## O que responder

Cite o código num comentário do PR ou numa issue.

| Código | Para | Pergunta | Recomendação |
|---|---|---|---|
| **H-01** | Todos | Qual opção, e qual é a segunda escolha? | A; se o teste falhar, B |
| **H-02** | Todos | Quem pode ter a conta do Azure? Que regiões o teste mostrou? | Quem se forma por último |
| **H-03** | Todos | Se for B, C, E ou G: quem paga ou põe o cartão? | Só com acordo explícito da pessoa |
| **H-04** | Todos | Qual endereço? Grátis no DuckDNS (`rastro-pb.duckdns.org`, se estiver livre) ou domínio próprio `.com.br`, cerca de R$ 40 por ano? | DuckDNS agora; domínio próprio se o site for durar |
| **H-05** | Todos | As imagens no GHCR, hoje privadas, podem ficar públicas? O código já é público, mas **essa mudança não pode ser desfeita**. [[32]](https://docs.github.com/en/packages/learn-github-packages/configuring-a-packages-access-control-and-visibility) | Sim, depois de conferir que não há segredo nelas. Privadas exigem um token pessoal no servidor |
| **H-06** | Professor | O LAViD ou a STI pode ceder um servidor? Aceita Docker? Libera as portas 80 e 443 e a saída para `ghcr.io`? Quem responde por ele? | Pedir já, mesmo usando outra opção antes |
| **H-07** | Professor | Até quando o site precisa ficar no ar? | — |

**Para destravar, bastam H-01, H-02 e H-05.** O H-04 pode vir até a criação do servidor.

## O que vale para qualquer escolha

- Guardar cópias do banco fora do fornecedor.
- Manter o endereço separado do servidor, para trocar de máquina sem trocar de URL.
- Nunca colocar senha, chave ou token em PR, issue ou neste arquivo.
