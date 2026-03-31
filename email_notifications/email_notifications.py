"""
═══════════════════════════════════════════════════════════
  SISTEMA DE EMAIL & NOTIFICAÇÕES
  Envia emails HTML, alertas agendados e relatórios
═══════════════════════════════════════════════════════════

  INSTALAÇÃO:
    pip install schedule

  CONFIGURAÇÃO GMAIL:
    1. Ativa autenticação em 2 fatores na tua conta Google
    2. Vai a myaccount.google.com → Segurança → Palavras-passe de apps
    3. Gera uma palavra-passe para "Correio" e usa abaixo

  UTILIZAÇÃO:
    python email_notifications.py
"""

import os
import smtplib
import json
import schedule
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime
from pathlib import Path


# ─── CONFIGURAÇÃO ────────────────────────────────────────
CONFIG = {
    # Remetente
    "smtp_host":    "smtp.gmail.com",  # Gmail (ou smtp.mail.yahoo.com, etc.)
    "smtp_port":    587,
    "email_from":   "o-teu@gmail.com",
    "email_pass":   "xxxx xxxx xxxx xxxx",  # palavra-passe de app Google

    # Logging
    "log_file":     "email_log.json",
}
# ─────────────────────────────────────────────────────────


# ═══════════════════════════════════════════════════════════
#  EMAIL SENDER
# ═══════════════════════════════════════════════════════════

class EmailSender:
    """Envia emails com suporte a HTML, anexos e templates."""

    def __init__(self):
        self.config = CONFIG
        self.log_path = Path(CONFIG["log_file"])

    def _connect(self):
        server = smtplib.SMTP(self.config["smtp_host"], self.config["smtp_port"])
        server.starttls()
        server.login(self.config["email_from"], self.config["email_pass"])
        return server

    def send(
        self,
        to: str | list[str],
        subject: str,
        body_text: str = "",
        body_html: str = "",
        attachments: list[str] = None,
        cc: list[str] = None,
        bcc: list[str] = None,
    ) -> bool:
        """Envia um email. Suporta HTML, múltiplos destinatários e anexos."""
        to_list = [to] if isinstance(to, str) else to
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = self.config["email_from"]
        msg["To"]      = ", ".join(to_list)
        if cc:
            msg["Cc"] = ", ".join(cc)

        if body_text:
            msg.attach(MIMEText(body_text, "plain", "utf-8"))
        if body_html:
            msg.attach(MIMEText(body_html, "html", "utf-8"))
        elif body_text and not body_html:
            pass  # só texto simples

        for filepath in (attachments or []):
            path = Path(filepath)
            if path.exists():
                with open(path, "rb") as f:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(f.read())
                encoders.encode_base64(part)
                part.add_header("Content-Disposition",
                                f"attachment; filename={path.name}")
                msg.attach(part)

        all_recipients = to_list + (cc or []) + (bcc or [])

        try:
            server = self._connect()
            server.sendmail(self.config["email_from"], all_recipients, msg.as_string())
            server.quit()
            self._log(to_list, subject, "enviado")
            print(f"  ✓ Email enviado para {', '.join(to_list)}")
            return True
        except Exception as e:
            self._log(to_list, subject, f"erro: {e}")
            print(f"  ✗ Erro ao enviar email: {e}")
            return False

    def _log(self, recipients: list, subject: str, status: str):
        """Guarda registo de emails enviados."""
        entry = {
            "data":         datetime.now().isoformat(),
            "para":         recipients,
            "assunto":      subject,
            "estado":       status,
        }
        log_data = []
        if self.log_path.exists():
            try:
                log_data = json.loads(self.log_path.read_text())
            except Exception:
                pass
        log_data.append(entry)
        self.log_path.write_text(json.dumps(log_data, ensure_ascii=False, indent=2))


# ═══════════════════════════════════════════════════════════
#  TEMPLATES HTML
# ═══════════════════════════════════════════════════════════

class EmailTemplates:
    """Templates HTML prontos para usar."""

    @staticmethod
    def base(title: str, content: str, cta_text: str = "", cta_url: str = "") -> str:
        cta_block = ""
        if cta_text and cta_url:
            cta_block = f"""
            <div style="text-align:center;margin:32px 0">
              <a href="{cta_url}"
                 style="background:#111;color:#fff;padding:14px 32px;
                        border-radius:8px;text-decoration:none;
                        font-weight:600;font-size:15px">
                {cta_text}
              </a>
            </div>"""
        return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"/></head>
<body style="margin:0;padding:0;background:#f4f4f5;font-family:sans-serif">
  <table width="100%" cellpadding="0" cellspacing="0">
    <tr><td align="center" style="padding:40px 16px">
      <table width="600" style="background:#fff;border-radius:12px;
                                 overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,.08)">
        <tr>
          <td style="background:#111;padding:24px 32px">
            <p style="margin:0;color:#fff;font-size:18px;font-weight:700">{title}</p>
          </td>
        </tr>
        <tr>
          <td style="padding:32px">
            {content}
            {cta_block}
          </td>
        </tr>
        <tr>
          <td style="background:#f4f4f5;padding:20px 32px;text-align:center">
            <p style="margin:0;font-size:12px;color:#888">
              Enviado automaticamente · {datetime.now().strftime("%d/%m/%Y %H:%M")}
            </p>
          </td>
        </tr>
      </table>
    </td></tr>
  </table>
</body></html>"""

    @staticmethod
    def alert(title: str, message: str, level: str = "info") -> str:
        colors = {"info": "#3b82f6", "success": "#22c55e",
                  "warning": "#f59e0b", "error": "#ef4444"}
        color = colors.get(level, "#3b82f6")
        icons = {"info": "ℹ️", "success": "✅", "warning": "⚠️", "error": "❌"}
        icon = icons.get(level, "ℹ️")
        content = f"""
          <div style="border-left:4px solid {color};padding:16px 20px;
                       background:#fafafa;border-radius:0 8px 8px 0;margin-bottom:16px">
            <p style="margin:0 0 8px;font-weight:700;font-size:16px">{icon} {title}</p>
            <p style="margin:0;color:#555;font-size:14px;line-height:1.6">{message}</p>
          </div>"""
        return EmailTemplates.base(title, content)

    @staticmethod
    def report(title: str, rows: list[dict]) -> str:
        """Template de relatório com tabela de dados."""
        if not rows:
            return EmailTemplates.base(title, "<p>Sem dados.</p>")
        headers = list(rows[0].keys())
        th = "".join(
            f'<th style="text-align:left;padding:10px 14px;font-size:12px;'
            f'text-transform:uppercase;letter-spacing:.05em;color:#888">{h}</th>'
            for h in headers
        )
        body_rows = ""
        for i, row in enumerate(rows):
            bg = "#fafafa" if i % 2 else "#fff"
            tds = "".join(
                f'<td style="padding:10px 14px;font-size:14px;color:#333'
                f';border-top:1px solid #eee">{v}</td>'
                for v in row.values()
            )
            body_rows += f'<tr style="background:{bg}">{tds}</tr>'

        table = f"""
          <p style="font-size:13px;color:#888;margin-bottom:12px">
            {len(rows)} registos · {datetime.now().strftime("%d/%m/%Y")}
          </p>
          <table width="100%" cellspacing="0" style="border-collapse:collapse;
                 border:1px solid #eee;border-radius:8px;overflow:hidden">
            <thead style="background:#f4f4f5"><tr>{th}</tr></thead>
            <tbody>{body_rows}</tbody>
          </table>"""
        return EmailTemplates.base(title, table)


# ═══════════════════════════════════════════════════════════
#  AGENDADOR
# ═══════════════════════════════════════════════════════════

class EmailScheduler:
    """Agenda envio automático de emails recorrentes."""

    def __init__(self, sender: EmailSender):
        self.sender = sender
        self.jobs = []

    def add_daily(self, hour: str, recipients: list[str],
                  subject: str, body_fn):
        """Agenda email diário. body_fn é uma função que retorna o HTML."""
        def job():
            html = body_fn()
            self.sender.send(recipients, subject, body_html=html)
            print(f"  ✓ Email diário enviado: {subject}")

        schedule.every().day.at(hour).do(job)
        self.jobs.append({"tipo": "diário", "hora": hour, "assunto": subject})
        print(f"  + Agendado: {subject} todos os dias às {hour}")

    def add_weekly(self, weekday: str, hour: str, recipients: list[str],
                   subject: str, body_fn):
        """Agenda email semanal. weekday: 'monday', 'friday', etc."""
        def job():
            html = body_fn()
            self.sender.send(recipients, subject, body_html=html)

        getattr(schedule.every(), weekday).at(hour).do(job)
        self.jobs.append({"tipo": "semanal", "dia": weekday, "hora": hour})
        print(f"  + Agendado: {subject} toda {weekday} às {hour}")

    def run(self):
        """Inicia o loop de agendamento (corre indefinidamente)."""
        print(f"\n  ▶ Agendador iniciado com {len(self.jobs)} job(s)")
        print("  Pressiona Ctrl+C para parar.\n")
        while True:
            schedule.run_pending()
            time.sleep(30)


# ═══════════════════════════════════════════════════════════
#  EXEMPLO DE USO
# ═══════════════════════════════════════════════════════════

def main():
    print("\n═══════════════════════════════════════")
    print("  EMAIL & NOTIFICAÇÕES")
    print("═══════════════════════════════════════\n")

    sender = EmailSender()

    # ── Exemplo 1: Email de alerta simples ──
    # html = EmailTemplates.alert(
    #     title="Servidor em baixo",
    #     message="O servidor api.exemplo.com não está a responder desde as 14:32.",
    #     level="error"
    # )
    # sender.send(
    #     to="admin@exemplo.com",
    #     subject="🚨 Alerta: Servidor em baixo",
    #     body_html=html
    # )

    # ── Exemplo 2: Relatório com tabela ──
    # dados = [
    #     {"Nome": "Ana", "Vendas": "€1.200", "Estado": "✅ Pago"},
    #     {"Nome": "Rui", "Vendas": "€850",   "Estado": "⏳ Pendente"},
    # ]
    # html = EmailTemplates.report("Relatório de Vendas — Semana 12", dados)
    # sender.send(
    #     to=["gestor@empresa.com", "diretor@empresa.com"],
    #     subject="📊 Relatório Semanal de Vendas",
    #     body_html=html
    # )

    # ── Exemplo 3: Email agendado diariamente às 08:00 ──
    # scheduler = EmailScheduler(sender)
    # scheduler.add_daily(
    #     hour="08:00",
    #     recipients=["tu@email.com"],
    #     subject="📅 Resumo do dia",
    #     body_fn=lambda: EmailTemplates.alert(
    #         "Bom dia!", "O teu resumo diário está pronto.", "info"
    #     )
    # )
    # scheduler.run()

    print("  Descomenta os exemplos acima para usar.\n")
    print("  Módulos disponíveis:")
    print("    • EmailSender    — envia emails com HTML e anexos")
    print("    • EmailTemplates — templates prontos (alerta, relatório)")
    print("    • EmailScheduler — agenda envios recorrentes\n")


if __name__ == "__main__":
    main()
