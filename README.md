# Surebets — Painel de arbitragem esportiva

Painel privado (com login por senha) que busca odds de várias casas de apostas
**ao vivo, direto do navegador**, e detecta **surebets** (arbitragem): situações
em que dá pra apostar em todos os resultados de um evento, em casas diferentes, e
garantir lucro independente do placar.

> Apostas envolvem risco. Confira sempre as odds, limites e regras na casa antes
> de apostar. Surebets podem desaparecer em segundos e algumas casas restringem
> contas de arbitradores.

## Como funciona

```
build.py ─ encripta (senha) a config (chave da API + esportes) ─> docs/config.enc.json
                                                                        │
                                     GitHub Actions ──> GitHub Pages ────┤
                                                                        ▼
  Navegador: login ─> descriptografa a config ─> consulta The Odds API a cada X s
             (só enquanto logado e com a aba aberta) ─> calcula surebets ─> mostra
```

- **Atualização sob demanda:** as odds só são buscadas **enquanto você está
  logada e com a aba aberta**. Ao sair/fechar (ou trocar de aba), o consumo para.
  Isso evita gastar a cota da API 24/7.
- **Fonte de odds:** [The Odds API](https://the-odds-api.com). A chamada é feita
  do próprio navegador (a API libera CORS).
- **Detecção (no navegador):** para cada evento, pega a melhor odd de cada
  resultado entre as casas. Se `soma(1/odd) < 1`, é surebet, com lucro
  `(1/soma) - 1`. O mesmo algoritmo está em `scripts/surebet_engine.py` (usado
  nos testes como referência).
- **Acesso restrito:** a config (incluindo a chave da API) é **criptografada com
  a senha** (PBKDF2-SHA256 200k + AES-GCM) no build. O arquivo publicado
  (`docs/config.enc.json`) é inútil sem a senha — o navegador deriva a chave e
  descriptografa só após o login.

## Cota da API (importante)

Cada atualização consulta a API uma vez por esporte selecionado (× regiões). No
plano grátis são **500 requisições/mês**, então polling rápido gasta rápido:

| Config | Consumo aproximado |
| --- | --- |
| 1 esporte, 1 região, a cada 10 s | ~6 req/min |
| 8 esportes, 2 regiões, a cada 10 s | ~96 req/min |

O painel mostra **"requisições restantes"** ao vivo e deixa você regular o
intervalo e os esportes. Para uso intenso, contrate um plano pago do The Odds API
e ajuste o intervalo.

## Rodando localmente

```bash
pip install -r requirements.txt
cd scripts
export DASHBOARD_PASSWORD="suasenha"      # senha de acesso ao painel
export THE_ODDS_API_KEY="..."             # sem ela, o painel abre em modo demo
python build.py
python -m http.server 8000 --directory ../docs   # abra http://localhost:8000
```

> O login usa Web Crypto, que exige contexto seguro: use `http://localhost` ou
> `https://` (não abra o `index.html` direto pelo `file://`).

Variáveis opcionais: `SUREBETS_SPORTS` (lista separada por vírgula — por padrão o
build seleciona automaticamente os esportes em temporada), `SUREBETS_REGIONS`
(padrão `eu,uk`), `SUREBETS_POLL_SECONDS` (padrão `10`).

## Testes

```bash
cd scripts && python test_surebets.py
```

## Deploy (GitHub Pages + Actions)

O workflow `.github/workflows/update.yml` reconstrói e publica o painel a cada
`push` na `main` (ou manualmente em **Actions → Run workflow**). Não há mais job
agendado: quem consome a API agora é o navegador, sob demanda.

Configure dois **secrets** (`Settings → Secrets and variables → Actions`):

| Secret | Descrição |
| --- | --- |
| `DASHBOARD_PASSWORD` | Senha de acesso ao painel |
| `THE_ODDS_API_KEY` | Chave do The Odds API |

E habilite o GitHub Pages com origem **GitHub Actions**.

## Limitações

- **Segurança do login:** é no lado do cliente. Bloqueia acesso casual e mantém a
  config criptografada, mas uma pessoa logada consegue extrair a chave da API do
  navegador. Como o acesso é restrito por senha e de uso pessoal, é aceitável —
  mas rotacione a chave se a senha vazar.
- **Cota:** o plano grátis tem limite mensal; monitore o contador no painel.
- **Nem toda surebet é executável:** limites de aposta, mudança de odd, casas de
  câmbio (exchanges) com liquidez baixa, regras de cancelamento. O painel já
  descarta odds absurdas (> 50), mas **sempre valide antes de apostar**.
