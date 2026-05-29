# app/core/email.py
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os

from app.core.config import settings

logger = logging.getLogger("app.email")


class EmailService:
    @staticmethod
    async def send_invite_email(to_email: str, invite_token: str, organization_name: str) -> None:
        invite_url = f"{settings.frontend_origin}/auth/accept-invite?token={invite_token}"

        subject = f"Invitación a unirte a {organization_name} en FUNDEMAR MONITOREA"
        
        html_content = f"""<!DOCTYPE html>
<html>
<head>
  <style>
    body {{ font-family: 'Helvetica Neue', Arial, sans-serif; background-color: #f4f7f6; margin: 0; padding: 0; }}
    .card {{ background-color: #ffffff; max-width: 600px; margin: 40px auto; padding: 40px; border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.05); border: 1px solid #e1e8e5; }}
    .logo {{ color: #0F6E56; font-size: 24px; font-weight: bold; margin-bottom: 20px; text-align: center; }}
    .header {{ font-size: 20px; font-weight: bold; color: #2d3748; margin-bottom: 16px; }}
    .content {{ font-size: 15px; color: #4a5568; line-height: 1.6; margin-bottom: 30px; }}
    .btn {{ display: inline-block; background-color: #0F6E56; color: #ffffff !important; padding: 12px 28px; border-radius: 8px; font-weight: bold; text-decoration: none; text-align: center; }}
    .footer {{ font-size: 12px; color: #a0aec0; margin-top: 40px; text-align: center; border-top: 1px solid #edf2f7; padding-top: 20px; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="logo">FUNDEMAR MONITOREA</div>
    <div class="header">¡Has sido invitado a unirte a {organization_name}!</div>
    <div class="content">
      Hola,<br/><br/>
      Te han invitado a formar parte de la plataforma de monitoreo y conservación marina **Oceanus** para cooperar con la organización **{organization_name}**.<br/><br/>
      Para aceptar tu invitación y configurar tu cuenta, por favor haz clic en el siguiente botón:
    </div>
    <div style="text-align: center;">
      <a href="{invite_url}" class="btn">Aceptar Invitación</a>
    </div>
    <div class="content" style="margin-top: 30px;">
      Si el botón no funciona, puedes copiar y pegar el siguiente enlace en tu navegador:<br/>
      <a href="{invite_url}" style="color: #0F6E56;">{invite_url}</a>
    </div>
    <div class="footer">
      Este es un correo automático enviado por Oceanus. Por favor, no respondas a este mensaje.
    </div>
  </div>
</body>
</html>
"""

        text_content = f"""
FUNDEMAR MONITOREA

¡Has sido invitado a unirte a {organization_name}!

Hola,

Te han invitado a formar parte de la plataforma de monitoreo y conservación marina Oceanus para cooperar con la organización {organization_name}.

Para aceptar tu invitación y configurar tu cuenta, por favor ingresa al siguiente enlace:
{invite_url}

Este es un correo automático enviado por Oceanus. Por favor, no respondas a este mensaje.
"""

        # Log to file in scratch directory in local development for easier developer inspection
        if settings.app_env == "local" or not settings.smtp_host or settings.smtp_host == "localhost":
            scratch_dir = "/app/scratch" if os.path.exists("/app") else "./scratch"
            os.makedirs(scratch_dir, exist_ok=True)
            log_filepath = os.path.join(scratch_dir, f"invite_{to_email}.html")
            
            try:
                with open(log_filepath, "w", encoding="utf-8") as f:
                    f.write(html_content)
                logger.info(f"DEVELOPMENT OVERRIDE: Invite email logged to {log_filepath}")
            except Exception as e:
                logger.error(f"Failed to log invite email to file: {e}")
                
            print("════════════════════════════════════════════════════════════════════")
            print(f"DEVELOPMENT INVITE EMAIL SENT TO: {to_email}")
            print(f"INVITE URL: {invite_url}")
            print("════════════════════════════════════════════════════════════════════")
            return

        # Real SMTP delivery for production
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = settings.smtp_from_email
            msg["To"] = to_email

            msg.attach(MIMEText(text_content, "plain", "utf-8"))
            msg.attach(MIMEText(html_content, "html", "utf-8"))

            # Run in a synchronous block inside thread or execute synchronously (standard for SMTP)
            server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10)
            if settings.smtp_use_tls:
                server.starttls()
            if settings.smtp_username and settings.smtp_password:
                server.login(settings.smtp_username, settings.smtp_password)
            server.sendmail(settings.smtp_from_email, to_email, msg.as_string())
            server.quit()
            logger.info(f"Invite email sent to {to_email} successfully via SMTP.")
        except Exception as e:
            logger.error(f"Failed to send invite email to {to_email} via SMTP: {e}")
            # Fallback to local logs
            logger.warning(f"CRITICAL FALLBACK: Invite token for {to_email} is: {invite_token}")

    @staticmethod
    async def send_contact_confirmation_email(to_email: str, name: str, org_name: str) -> None:
        subject = f"¡Gracias por tu interés en apoyar a {org_name}!"
        
        html_content = f"""<!DOCTYPE html>
<html>
<head>
  <style>
    body {{ font-family: 'Helvetica Neue', Arial, sans-serif; background-color: #f4f7f6; margin: 0; padding: 0; }}
    .card {{ background-color: #ffffff; max-width: 600px; margin: 40px auto; padding: 40px; border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.05); border: 1px solid #e1e8e5; }}
    .logo {{ color: #0F6E56; font-size: 24px; font-weight: bold; margin-bottom: 20px; text-align: center; }}
    .header {{ font-size: 20px; font-weight: bold; color: #2d3748; margin-bottom: 16px; }}
    .content {{ font-size: 15px; color: #4a5568; line-height: 1.6; margin-bottom: 30px; }}
    .footer {{ font-size: 12px; color: #a0aec0; margin-top: 40px; text-align: center; border-top: 1px solid #edf2f7; padding-top: 20px; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="logo">{org_name} &times; Oceanus</div>
    <div class="header">¡Hola, {name}!</div>
    <div class="content">
      Hemos recibido tu mensaje de contacto / compromiso de donación a través de nuestro portal público de impacto en **Oceanus**.<br/><br/>
      Valoramos enormemente tu compromiso y dedicación para ayudarnos a preservar y restaurar los arrecifes de coral y ecosistemas marinos del Caribe.<br/><br/>
      Un miembro de nuestro equipo científico y de desarrollo de alianzas se pondrá en contacto contigo en breve para coordinar los siguientes pasos de tu contribución.<br/><br/>
      ¡Sigamos construyendo juntos un océano azul y saludable!
    </div>
    <div class="footer">
      Este es un correo automático enviado por Oceanus en nombre de {org_name}. Por favor, no respondas a este mensaje.
    </div>
  </div>
</body>
</html>
"""

        text_content = f"""
{org_name} &times; Oceanus

¡Hola, {name}!

Hemos recibido tu mensaje de contacto / compromiso de donación a través de nuestro portal público de impacto en Oceanus.

Valoramos enormemente tu compromiso y dedicación para ayudarnos a preservar y restaurar los arrecifes de coral y ecosistemas marinos del Caribe.

Un miembro de nuestro equipo científico y de desarrollo de alianzas se pondrá en contacto contigo en breve para coordinar los siguientes pasos de tu contribución.

¡Sigamos construyendo juntos un océano azul y saludable!

Este es un correo automático enviado por Oceanus en nombre de {org_name}. Por favor, no respondas a este mensaje.
"""

        # Log to file in scratch directory in local development
        if settings.app_env == "local" or not settings.smtp_host or settings.smtp_host == "localhost":
            scratch_dir = "/app/scratch" if os.path.exists("/app") else "./scratch"
            os.makedirs(scratch_dir, exist_ok=True)
            log_filepath = os.path.join(scratch_dir, f"contact_{to_email}.html")
            
            try:
                with open(log_filepath, "w", encoding="utf-8") as f:
                    f.write(html_content)
                logger.info(f"DEVELOPMENT OVERRIDE: Contact email logged to {log_filepath}")
            except Exception as e:
                logger.error(f"Failed to log contact email to file: {e}")
            return

        # Real SMTP delivery for production
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = settings.smtp_from_email
            msg["To"] = to_email

            msg.attach(MIMEText(text_content, "plain", "utf-8"))
            msg.attach(MIMEText(html_content, "html", "utf-8"))

            server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10)
            if settings.smtp_use_tls:
                server.starttls()
            if settings.smtp_username and settings.smtp_password:
                server.login(settings.smtp_username, settings.smtp_password)
            server.sendmail(settings.smtp_from_email, to_email, msg.as_string())
            server.quit()
            logger.info(f"Contact email sent to {to_email} successfully via SMTP.")
        except Exception as e:
            logger.error(f"Failed to send contact email to {to_email} via SMTP: {e}")

