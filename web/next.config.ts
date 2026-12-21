import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Imagem Docker mínima (web/Dockerfile).
  output: "standalone",
  // Sem Cache Components: as páginas dependem da API e são montadas inteiras na hora do
  // pedido, sem streaming. Assim funcionam sem JavaScript e um 404 da API vira HTTP 404
  // (com Cache Components o shell sai antes e o status fica sempre 200).
  // Metadados sem streaming para todos: o <head> (og:title etc.) vai inteiro na resposta e
  // um notFound() em generateMetadata devolve 404 de verdade.
  htmlLimitedBots: /.*/,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
