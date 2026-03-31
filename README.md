# 🤖 Python Automation Pack

**4 scripts prontos a usar para automatizar o teu trabalho.**

---

## 📦 O que está incluído

| Script | O que faz |
|--------|-----------|
| `web_scraping/scraper.py` | Extrai dados de qualquer site para CSV, JSON ou Excel |
| `files_folders/organizer.py` | Organiza pastas automaticamente por tipo, data ou tamanho |
| `apis_integrations/api_integrations.py` | Conecta Notion, Airtable, OpenAI, Slack e webhooks |
| `email_notifications/email_notifications.py` | Envia emails HTML, alertas e relatórios agendados |

---

## ⚡ Instalação rápida

```bash
pip install requests beautifulsoup4 pandas openpyxl schedule
```

---

## 🚀 Como usar cada script

### 1. Web Scraper (`scraper.py`)
Abre o ficheiro e edita a secção `CONFIG`:
```python
CONFIG = {
    "url": "https://o-teu-site.com",
    "output_format": "csv",       # csv, json ou excel
    "selector_items": "div.card", # CSS selector
    "fields": {
        "titulo": "h2",
        "preco":  "span.price",
    }
}
```
```bash
python scraper.py
```

---

### 2. Organizador de Ficheiros (`organizer.py`)
```python
CONFIG = {
    "source_folder": r"C:\Users\TuNome\Downloads",
    "mode": "type",     # type, date ou size
    "dry_run": True,    # muda para False para executar
}
```
```bash
python organizer.py
```

---

### 3. Integrações API (`api_integrations.py`)
Cria um ficheiro `.env` na mesma pasta:
```
NOTION_TOKEN=secret_xxx
OPENAI_API_KEY=sk-xxx
SLACK_WEBHOOK_URL=https://hooks.slack.com/...
AIRTABLE_TOKEN=patXXX
```
```python
from api_integrations import NotionAPI, SlackNotifier

notion = NotionAPI()
pages = notion.query_database("database-id")

slack = SlackNotifier()
slack.send("✅ Pipeline concluído!")
```

---

### 4. Email & Notificações (`email_notifications.py`)
```python
from email_notifications import EmailSender, EmailTemplates

sender = EmailSender()
html = EmailTemplates.alert("Alerta!", "Servidor em baixo.", level="error")
sender.send("admin@empresa.com", "🚨 Alerta crítico", body_html=html)
```

---

## 🛠 Requisitos

- Python 3.10+
- Bibliotecas: ver topo de cada ficheiro

---

## 📄 Licença

Uso pessoal e comercial permitido. Não redistribuir o código original.

---

*Criado com ❤️ · Suporte via email*
