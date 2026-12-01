from html import escape


def passwordResetHtml(reset_link: str) -> str:
    link = escape(reset_link)
    return f"""<html>
<body>
<p>Cześć,</p>
<p>otrzymaliśmy prośbę o zresetowanie hasła do Twojego konta w EduEvent.</p>
<p><a href="{link}">Ustaw nowe hasło</a></p>
<p>Jeśli ta prośba nie pochodzi od Ciebie, zignoruj tę wiadomość.</p>
</body>
</html>"""
