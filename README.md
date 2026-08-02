# PromosBlack — Site de Ofertas

Site em Flask que reaproveita a lógica do seu script original (busca na
Amazon + filtro de 20% de desconto + post pronto para WhatsApp) e mostra
tudo num painel com login.

## Estrutura

```
promosblack/
├── app.py              # rotas Flask (login, dashboard, geração de post)
├── scraper.py          # lógica de busca/filtro (baseada no seu script)
├── requirements.txt
├── templates/
│   ├── login.html
│   └── dashboard.html
└── static/
    └── style.css       # identidade visual preto + dourado ("PromosBlack")
```

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

Acesse `http://localhost:5000`.

**Login:** usuário `Promosblack`, senha `123` (conforme pedido).

## Configurando as credenciais reais

Por padrão o site roda em **modo demonstração** (3 produtos fictícios), só
para você ver o layout funcionando. Para puxar ofertas reais da Amazon,
defina estas variáveis de ambiente antes de rodar o `app.py`:

```bash
export AMAZON_KEY="sua_access_key"
export AMAZON_SECRET="seu_secret_key"
export AMAZON_TAG="matheusalv0a2-20"
export AMAZON_COUNTRY="BR"

export WHATSAPP_API_URL="http://localhost:8080/message/sendText"
export WHATSAPP_API_KEY="sua_chave_whatsapp"
export WHATSAPP_GROUP_ID="1203630123456789@g.us"

export FLASK_SECRET_KEY="uma_chave_aleatoria_longa"
```

No Windows (PowerShell): `$env:AMAZON_KEY="..."`.

## ⚠️ Avisos importantes antes de publicar isso na internet

1. **Login hardcoded:** o usuário/senha fixos (`Promosblack` / `123`) foram
   feitos exatamente como pedido, mas são fáceis de adivinhar e a senha é
   curta. Isso é adequado para testar localmente ou numa rede fechada — não
   para expor publicamente. Se for publicar, troque a senha para algo forte
   (via `SITE_USER` / `SITE_PASS`) e considere um sistema de login de
   verdade com hash de senha.
2. **Nunca deixe chaves reais (Amazon, WhatsApp) escritas direto no código.**
   O `scraper.py` já foi ajustado para ler tudo de variáveis de ambiente —
   mantenha assim, principalmente se for subir isso para o GitHub.
3. O botão "Gerar post" hoje só **copia o texto** para você colar no
   WhatsApp manualmente. Se quiser que ele **envie automaticamente** para o
   grupo, chame a rota com `?enviar=1` (`/api/whatsapp/<asin>?enviar=1`) —
   isso depende do seu servidor Evolution API / Wppconnect estar rodando e
   configurado nas variáveis `WHATSAPP_*`.

## Sobre a identidade visual

Não consegui acessar o perfil `x.com/PromosBlack_` diretamente (o X/Twitter
não é acessível pelas ferramentas de navegação disponíveis aqui), então a
paleta preto + dourado + vermelho foi criada a partir do próprio nome
"PromosBlack" e da linguagem visual comum de canais de promoção (etiqueta de
preço, ficha perfurada, ribbon de desconto). Se você me passar um print de
tela do perfil ou as cores/fonte exatas que ele usa, eu ajusto o
`static/style.css` para bater certinho com a identidade real.
