# Surebets — Painel de arbitragem esportiva

Painel privado (com login por senha) que coleta odds de várias casas de apostas
e detecta **surebets** (arbitragem): situações em que dá pra apostar em todos os
resultados de um evento, em casas diferentes, e garantir lucro independente do
placar.

> Apostas envolvem risco. Confira sempre as odds, limites e regras na casa antes
> de apostar. Surebets podem desaparecer em segundos e algumas casas restringem
> contas de arbitradores.

## Como funciona

```
The Odds API ──> fetch_odds.py ──> surebet_engine.py ──> build.py
                                                            │
                          encrypt (senha) ─────────────────┤
                                                            ▼
                                              docs/index.html + docs/data.enc.json
                                                            │
                                              GitHub Actions ──> GitHub Pages
```

- **Fonte de odds:** [The Odds API](https://the-odds-api.com) (plano grátis:
  500 requisições/mês). Sem chave, o painel usa dados de exemplo (modo demo).
- **Detecção:** para cada mercado, pega a melhor odd de cada resultado entre as
  casas. Se `soma(1/odd) < 1`, é surebet. O lucro é `(1/soma) - 1`.
- **Acesso restrito:** o conteúdo é **criptografado com a senha** (PBKDF2 +
  AES-GCM) no momento do build. O arquivo publicado (`docs/data.enc.json`) é
  inútil sem a senha — o navegador deriva a chave e descriptografa só após o
  login. As odds em texto puro (`data/*.json`) nunca são publicadas.

## Rodando localmente

```bash
pip install -r requirements.txt
cd scripts
export DASHBOARD_PASSWORD="suasenha"      # senha de acesso ao painel
export THE_ODDS_API_KEY="..."             # opcional; sem ela usa dados demo
python build.py
python -m http.server 8000 --directory ../docs   # abra http://localhost:8000
```

> O login usa Web Crypto, que exige contexto seguro: use `http://localhost` ou
> `https://` (não abra o `index.html` direto pelo `file://`).

## Testes

```bash
cd scripts && python test_surebets.py
```

## Deploy (GitHub Pages + Actions)

O workflow `.github/workflows/update.yml` reconstrói o painel a cada 30 min e
publica no GitHub Pages. Configure dois **secrets** no repositório
(`Settings → Secrets and variables → Actions`):

| Secret | Descrição |
| --- | --- |
| `DASHBOARD_PASSWORD` | Senha de acesso ao painel |
| `THE_ODDS_API_KEY` | Chave do The Odds API (opcional) |

E habilite o GitHub Pages com origem **GitHub Actions**.

## Limitações

- Login no lado do cliente: bloqueia acesso casual e mantém os dados
  criptografados, mas não substitui um backend com autenticação de servidor.
- Plano grátis do The Odds API tem cota mensal; ajuste `DEFAULT_SPORTS` e o
  cron conforme o uso.
- Nem toda surebet é executável (limites de aposta, mudança de odd, regras de
  cancelamento). Sempre valide antes de apostar.
