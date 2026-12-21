import { formatarDataHora } from "@/lib/formato";

export function VersaoTraducao(p: {
  versao: number;
  publicadaEm: string;
  responsavel: string;
  aprovadaPor: string;
  nota: string;
}) {
  return (
    <section aria-labelledby="sobre-tabela" className="mt-10 border-t border-border pt-6">
      <h2 id="sobre-tabela" className="text-xl font-semibold">
        Sobre esta tabela de tradução
      </h2>
      <dl className="mt-3 space-y-2">
        <div>
          <dt className="text-sm text-muted-foreground">Versão</dt>
          <dd>
            {p.versao}, publicada em{" "}
            <time dateTime={p.publicadaEm}>{formatarDataHora(p.publicadaEm)}</time>
          </dd>
        </div>
        <div>
          <dt className="text-sm text-muted-foreground">Quem escreveu</dt>
          <dd>{p.responsavel}</dd>
        </div>
        <div>
          <dt className="text-sm text-muted-foreground">Quem aprovou</dt>
          <dd>{p.aprovadaPor}</dd>
        </div>
        {p.nota ? (
          <div>
            <dt className="text-sm text-muted-foreground">Nota</dt>
            <dd>{p.nota}</dd>
          </div>
        ) : null}
      </dl>
    </section>
  );
}
